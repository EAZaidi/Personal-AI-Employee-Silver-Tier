"""
Gmail Watcher — Silver Tier
============================
Polls Gmail every 2 minutes for unread messages in the inbox.
For each new unread email, creates a .md action file in Needs_Action/
and marks the email as read in Gmail so it won't be processed again.

Prerequisites:
  1. Run `uv sync` to install dependencies
  2. Run `uv run python watchers/generate_token.py` to authorize Gmail
  3. Ensure watchers/token.json exists

Usage:
  uv run python watchers/gmail_watcher.py
"""

import base64
import email as email_lib
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    print("ERROR: Google API libraries not installed.")
    print("Run: uv sync")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
VAULT_PATH = PROJECT_ROOT / "AI_Employee_Vault"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
LOGS = VAULT_PATH / "Logs"
TOKEN_PATH = Path(__file__).resolve().parent / "token.json"
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"

# How many emails to fetch per poll (max Gmail API allows per request)
MAX_RESULTS = 20

# Poll interval in seconds
POLL_INTERVAL = int(os.getenv("GMAIL_POLL_INTERVAL", "120"))

# Gmail query — change to 'is:unread' to catch everything
GMAIL_QUERY = os.getenv("GMAIL_QUERY", "is:unread label:inbox")

# Priority keywords — emails containing these get priority:high
PRIORITY_KEYWORDS = [
    "urgent", "asap", "invoice", "payment", "deadline",
    "important", "action required", "overdue", "immediately",
]

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]


# ---------------------------------------------------------------------------
# Logging setup (matches filesystem_watcher.py pattern)
# ---------------------------------------------------------------------------
def setup_logging() -> logging.Logger:
    logger = logging.getLogger("GmailWatcher")
    logger.setLevel(logging.INFO)

    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(console)

    LOGS.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fh = logging.FileHandler(LOGS / f"{today}.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(fh)

    return logger


logger = setup_logging()


def log_action(action_type: str, details: dict) -> None:
    """Append a structured JSON log entry to today's audit log."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_type": action_type,
        "actor": "gmail_watcher",
        **details,
    }
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Gmail authentication
# ---------------------------------------------------------------------------
def get_gmail_service():
    """Load credentials and return an authenticated Gmail API service."""
    if not TOKEN_PATH.exists():
        logger.error(f"token.json not found at: {TOKEN_PATH}")
        logger.error("Run: uv run python watchers/generate_token.py")
        sys.exit(1)

    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    # Refresh if expired
    if creds.expired and creds.refresh_token:
        logger.info("Refreshing expired Gmail token...")
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
        logger.info("Token refreshed and saved.")

    if not creds.valid:
        logger.error("Gmail credentials invalid. Re-run: uv run python watchers/generate_token.py")
        sys.exit(1)

    return build("gmail", "v1", credentials=creds)


# ---------------------------------------------------------------------------
# Email parsing helpers
# ---------------------------------------------------------------------------
def _decode_base64(data: str) -> str:
    """Decode a base64url-encoded Gmail payload body."""
    try:
        padded = data + "=" * (4 - len(data) % 4)
        return base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")
    except Exception:
        return ""


def extract_body(payload: dict, max_chars: int = 1500) -> str:
    """
    Recursively extract the plain-text body from a Gmail message payload.
    Falls back to HTML → strip tags if no plain text found.
    """
    mime = payload.get("mimeType", "")

    # Simple text/plain
    if mime == "text/plain":
        data = payload.get("body", {}).get("data", "")
        return _decode_base64(data)[:max_chars] if data else ""

    # Simple text/html — strip tags
    if mime == "text/html":
        data = payload.get("body", {}).get("data", "")
        if data:
            raw = _decode_base64(data)
            clean = re.sub(r"<[^>]+>", " ", raw)
            clean = re.sub(r"\s+", " ", clean).strip()
            return clean[:max_chars]
        return ""

    # Multipart — recurse into parts
    if mime.startswith("multipart/"):
        parts = payload.get("parts", [])
        # Prefer text/plain, then text/html
        for preferred_mime in ("text/plain", "text/html"):
            for part in parts:
                if part.get("mimeType") == preferred_mime:
                    result = extract_body(part, max_chars)
                    if result:
                        return result
        # Fallback: recurse into all parts
        for part in parts:
            result = extract_body(part, max_chars)
            if result:
                return result

    return ""


def extract_headers(payload: dict) -> dict:
    """Return a dict of important headers from a Gmail payload."""
    headers = {}
    for h in payload.get("headers", []):
        name = h["name"].lower()
        if name in ("from", "to", "subject", "date", "reply-to"):
            headers[name] = h["value"]
    return headers


def detect_priority(subject: str, snippet: str) -> str:
    """Return 'high' if priority keywords found, else 'medium'."""
    combined = (subject + " " + snippet).lower()
    for kw in PRIORITY_KEYWORDS:
        if kw in combined:
            return "high"
    return "medium"


# ---------------------------------------------------------------------------
# Needs_Action file creation
# ---------------------------------------------------------------------------
def create_action_file(message_id: str, headers: dict, body: str, snippet: str) -> Path:
    """Write a Needs_Action .md file for an incoming email."""
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")

    sender = headers.get("from", "Unknown Sender")
    subject = headers.get("subject", "No Subject")
    date = headers.get("date", now.isoformat())
    reply_to = headers.get("reply-to", sender)

    # Sanitize subject for filename
    safe_subject = re.sub(r"[^\w\s-]", "", subject)[:40].replace(" ", "_")
    filename = f"EMAIL_{safe_subject}_{timestamp}.md"

    priority = detect_priority(subject, snippet)

    content = f"""---
type: email
gmail_id: {message_id}
from: {sender}
reply_to: {reply_to}
subject: {subject}
date_received: {date}
received: {now.isoformat()}
priority: {priority}
status: pending
---

## Email: {subject}

- **From:** {sender}
- **Date:** {date}
- **Priority:** {priority}

## Content

{body if body else snippet}

## Suggested Actions
- [ ] Read and understand the email
- [ ] Draft a reply (use `send-email` skill)
- [ ] Forward to relevant party if needed
- [ ] Archive / move to Done when complete
"""

    filepath = NEEDS_ACTION / filename
    filepath.write_text(content, encoding="utf-8")
    logger.info(f"Created action file: {filename} | From: {sender} | Priority: {priority}")
    return filepath


# ---------------------------------------------------------------------------
# Main polling loop
# ---------------------------------------------------------------------------
class GmailWatcher:
    def __init__(self):
        self.service = get_gmail_service()

    def fetch_unread(self) -> list[dict]:
        """Fetch unread message summaries matching GMAIL_QUERY."""
        try:
            result = (
                self.service.users()
                .messages()
                .list(userId="me", q=GMAIL_QUERY, maxResults=MAX_RESULTS)
                .execute()
            )
            return result.get("messages", [])
        except HttpError as e:
            logger.error(f"Gmail API error fetching messages: {e}")
            return []

    def get_message(self, msg_id: str) -> dict | None:
        """Fetch full message details."""
        try:
            return (
                self.service.users()
                .messages()
                .get(userId="me", id=msg_id, format="full")
                .execute()
            )
        except HttpError as e:
            logger.error(f"Gmail API error fetching message {msg_id}: {e}")
            return None

    def mark_as_read(self, msg_id: str) -> None:
        """Remove UNREAD label — prevents re-processing on next poll."""
        try:
            self.service.users().messages().modify(
                userId="me",
                id=msg_id,
                body={"removeLabelIds": ["UNREAD"]},
            ).execute()
        except HttpError as e:
            logger.warning(f"Could not mark message {msg_id} as read: {e}")

    def poll_once(self) -> int:
        """Run one poll cycle. Returns number of new emails processed."""
        messages = self.fetch_unread()
        if not messages:
            return 0

        processed = 0
        for msg_summary in messages:
            msg_id = msg_summary["id"]
            msg = self.get_message(msg_id)
            if not msg:
                continue

            payload = msg.get("payload", {})
            snippet = msg.get("snippet", "")
            headers = extract_headers(payload)
            body = extract_body(payload)

            try:
                action_file = create_action_file(msg_id, headers, body, snippet)
                self.mark_as_read(msg_id)

                log_action(
                    "email_ingested",
                    {
                        "gmail_id": msg_id,
                        "from": headers.get("from", ""),
                        "subject": headers.get("subject", ""),
                        "action_file": action_file.name,
                        "priority": detect_priority(
                            headers.get("subject", ""), snippet
                        ),
                    },
                )
                processed += 1

            except Exception as e:
                logger.error(f"Failed to process message {msg_id}: {e}")
                log_action("email_ingest_failed", {"gmail_id": msg_id, "error": str(e)})

        return processed

    def run(self) -> None:
        """Main polling loop — runs until interrupted."""
        # Ensure output dirs exist
        NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
        LOGS.mkdir(parents=True, exist_ok=True)

        logger.info("=" * 55)
        logger.info("AI Employee - Gmail Watcher (Silver Tier)")
        logger.info(f"Query:    {GMAIL_QUERY}")
        logger.info(f"Interval: {POLL_INTERVAL}s ({POLL_INTERVAL // 60} min)")
        logger.info(f"Output:   {NEEDS_ACTION}")
        logger.info("=" * 55)

        log_action("watcher_started", {"query": GMAIL_QUERY, "interval": POLL_INTERVAL})

        try:
            while True:
                count = self.poll_once()
                if count:
                    logger.info(f"Processed {count} new email(s)")
                else:
                    logger.debug("No new emails.")
                time.sleep(POLL_INTERVAL)

        except KeyboardInterrupt:
            logger.info("Shutting down Gmail watcher...")
            log_action("watcher_stopped", {"reason": "keyboard_interrupt"})

        logger.info("Gmail watcher stopped.")


def main() -> None:
    watcher = GmailWatcher()
    watcher.run()


if __name__ == "__main__":
    main()
