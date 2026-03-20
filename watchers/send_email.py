"""
Gmail Send Utility — Silver Tier
==================================
Send an email via the Gmail API. Used by the `send-email` Agent Skill.

Respects the DRY_RUN environment variable:
  DRY_RUN=true  → logs the email without sending (safe for testing)
  DRY_RUN=false → sends the email for real

Usage (called by the send-email skill):
  uv run python watchers/send_email.py \\
      --to "client@example.com" \\
      --subject "January 2026 Invoice" \\
      --body "Please find attached..." \\
      --attachment "/path/to/invoice.pdf"   # optional

Exit codes:
  0 = success (or dry run)
  1 = error
"""

import argparse
import base64
import json
import logging
import os
import sys
from datetime import datetime, timezone
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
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
    print("ERROR: Google API libraries not installed. Run: uv sync")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Paths & configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
VAULT_PATH = PROJECT_ROOT / "AI_Employee_Vault"
LOGS = VAULT_PATH / "Logs"
TOKEN_PATH = Path(__file__).resolve().parent / "token.json"

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]

# Rate-limit state file
RATE_STATE_PATH = Path(__file__).resolve().parent / "send_rate_state.json"
MAX_EMAILS_PER_HOUR = 10


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("SendEmail")


def log_action(action_type: str, details: dict) -> None:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"
    LOGS.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_type": action_type,
        "actor": "send_email",
        **details,
    }
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------
def check_rate_limit() -> bool:
    """Return True if we can send (under hourly limit), False if blocked."""
    now = datetime.now(timezone.utc)
    state = {"sends": []}

    if RATE_STATE_PATH.exists():
        try:
            state = json.loads(RATE_STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass

    # Keep only sends from the last hour
    one_hour_ago = now.timestamp() - 3600
    recent = [ts for ts in state.get("sends", []) if ts > one_hour_ago]

    if len(recent) >= MAX_EMAILS_PER_HOUR:
        logger.error(
            f"Rate limit reached: {len(recent)}/{MAX_EMAILS_PER_HOUR} emails in the last hour."
        )
        return False

    return True


def record_send() -> None:
    """Record a successful send timestamp for rate limiting."""
    now = datetime.now(timezone.utc)
    state = {"sends": []}

    if RATE_STATE_PATH.exists():
        try:
            state = json.loads(RATE_STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass

    one_hour_ago = now.timestamp() - 3600
    recent = [ts for ts in state.get("sends", []) if ts > one_hour_ago]
    recent.append(now.timestamp())
    RATE_STATE_PATH.write_text(json.dumps({"sends": recent}), encoding="utf-8")


# ---------------------------------------------------------------------------
# Gmail authentication
# ---------------------------------------------------------------------------
def get_gmail_service():
    if not TOKEN_PATH.exists():
        logger.error(f"token.json not found: {TOKEN_PATH}")
        logger.error("Run: uv run python watchers/generate_token.py")
        sys.exit(1)

    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    if not creds.valid:
        logger.error("Gmail credentials invalid. Re-run generate_token.py")
        sys.exit(1)

    return build("gmail", "v1", credentials=creds)


# ---------------------------------------------------------------------------
# Message builder
# ---------------------------------------------------------------------------
def build_message(
    to: str,
    subject: str,
    body: str,
    attachment_path: str | None = None,
) -> dict:
    """Build a Gmail API message dict (base64url encoded)."""
    if attachment_path:
        msg = MIMEMultipart()
        msg["to"] = to
        msg["subject"] = subject
        msg.attach(MIMEText(body, "plain", "utf-8"))

        att_file = Path(attachment_path)
        if att_file.exists():
            with open(att_file, "rb") as f:
                att = MIMEApplication(f.read(), Name=att_file.name)
            att["Content-Disposition"] = f'attachment; filename="{att_file.name}"'
            msg.attach(att)
        else:
            logger.warning(f"Attachment not found: {attachment_path}")
    else:
        msg = MIMEText(body, "plain", "utf-8")
        msg["to"] = to
        msg["subject"] = subject

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    return {"raw": raw}


# ---------------------------------------------------------------------------
# Main send function
# ---------------------------------------------------------------------------
def send_email(
    to: str,
    subject: str,
    body: str,
    attachment: str | None = None,
) -> bool:
    """
    Send an email. Returns True on success, False on failure.
    Respects DRY_RUN environment variable.
    """
    if DRY_RUN:
        logger.info("[DRY RUN] Would send email:")
        logger.info(f"  To:      {to}")
        logger.info(f"  Subject: {subject}")
        logger.info(f"  Body:    {body[:100]}...")
        if attachment:
            logger.info(f"  Attach:  {attachment}")
        log_action(
            "email_dry_run",
            {"to": to, "subject": subject, "dry_run": True, "result": "skipped"},
        )
        return True

    if not check_rate_limit():
        log_action(
            "email_send_blocked",
            {"to": to, "subject": subject, "reason": "rate_limit"},
        )
        return False

    try:
        service = get_gmail_service()
        message = build_message(to, subject, body, attachment)
        sent = (
            service.users()
            .messages()
            .send(userId="me", body=message)
            .execute()
        )
        record_send()

        logger.info(f"Email sent successfully. Message ID: {sent.get('id')}")
        log_action(
            "email_sent",
            {
                "to": to,
                "subject": subject,
                "gmail_message_id": sent.get("id"),
                "has_attachment": bool(attachment),
                "dry_run": False,
                "result": "success",
            },
        )
        return True

    except HttpError as e:
        logger.error(f"Gmail API error: {e}")
        log_action(
            "email_send_failed",
            {"to": to, "subject": subject, "error": str(e), "result": "failed"},
        )
        return False

    except Exception as e:
        logger.error(f"Unexpected error sending email: {e}")
        log_action(
            "email_send_failed",
            {"to": to, "subject": subject, "error": str(e), "result": "failed"},
        )
        return False


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send an email via Gmail API (used by the send-email Agent Skill)"
    )
    parser.add_argument("--to", required=True, help="Recipient email address")
    parser.add_argument("--subject", required=True, help="Email subject line")
    parser.add_argument("--body", required=True, help="Email body text")
    parser.add_argument("--attachment", default=None, help="Optional file path to attach")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if DRY_RUN:
        logger.info("DRY_RUN=true — email will NOT be sent (set DRY_RUN=false to send for real)")

    success = send_email(
        to=args.to,
        subject=args.subject,
        body=args.body,
        attachment=args.attachment,
    )
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
