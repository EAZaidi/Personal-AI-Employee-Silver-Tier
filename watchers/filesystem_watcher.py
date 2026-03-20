"""
File System Watcher - Bronze Tier
Monitors the AI_Employee_Vault/Inbox/ folder for new files.
When a file is dropped in, creates a metadata .md file in Needs_Action/.
"""

import time
import logging
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# --- Configuration ---
VAULT_PATH = Path(__file__).resolve().parent.parent / "AI_Employee_Vault"
INBOX = VAULT_PATH / "Inbox"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
LOGS = VAULT_PATH / "Logs"
CHECK_INTERVAL = 1  # seconds between observer checks


def setup_logging() -> logging.Logger:
    """Configure logging to both console and vault log file."""
    logger = logging.getLogger("FileSystemWatcher")
    logger.setLevel(logging.INFO)

    # Console handler
    console = logging.StreamHandler()
    console.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(console)

    # File handler (daily log in vault)
    LOGS.mkdir(parents=True, exist_ok=True)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    file_handler = logging.FileHandler(LOGS / f"{today}.log", encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    )
    logger.addHandler(file_handler)

    return logger


logger = setup_logging()


def log_action(action_type: str, details: dict) -> None:
    """Append a structured JSON log entry to today's audit log."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_type": action_type,
        "actor": "filesystem_watcher",
        **details,
    }

    # Append to JSON-lines file
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


class InboxHandler(FileSystemEventHandler):
    """Handles new files dropped into the Inbox folder."""

    def on_created(self, event):
        if event.is_directory:
            return

        source = Path(event.src_path)

        # Ignore hidden files and .gitkeep
        if source.name.startswith("."):
            return

        logger.info(f"New file detected: {source.name}")
        self.process_file(source)

    def process_file(self, source: Path) -> None:
        """Create a metadata markdown file in Needs_Action and copy the file."""
        now = datetime.now(timezone.utc)
        timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")
        safe_name = source.stem.replace(" ", "_")

        # Copy original file to Needs_Action
        dest_file = NEEDS_ACTION / f"FILE_{safe_name}_{timestamp}{source.suffix}"
        try:
            shutil.copy2(source, dest_file)
        except Exception as e:
            logger.error(f"Failed to copy file: {e}")
            return

        # Create metadata markdown
        try:
            file_size = source.stat().st_size
        except OSError:
            file_size = 0

        metadata_content = f"""---
type: file_drop
original_name: {source.name}
size: {file_size}
received: {now.isoformat()}
priority: medium
status: pending
---

## New File Dropped

- **File:** {source.name}
- **Size:** {file_size} bytes
- **Received:** {now.strftime("%Y-%m-%d %H:%M:%S UTC")}
- **Location:** {dest_file.name}

## Suggested Actions
- [ ] Review file contents
- [ ] Categorize and process
- [ ] Move to /Done when complete
"""
        meta_path = NEEDS_ACTION / f"FILE_{safe_name}_{timestamp}.md"
        meta_path.write_text(metadata_content, encoding="utf-8")

        logger.info(f"Created action file: {meta_path.name}")

        # Audit log
        log_action(
            "file_ingested",
            {
                "source": source.name,
                "destination": dest_file.name,
                "metadata": meta_path.name,
                "size": file_size,
            },
        )


def main():
    """Start the file system watcher."""
    # Ensure directories exist
    INBOX.mkdir(parents=True, exist_ok=True)
    NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)

    logger.info("=" * 50)
    logger.info("AI Employee - File System Watcher (Bronze Tier)")
    logger.info(f"Monitoring: {INBOX}")
    logger.info(f"Output:     {NEEDS_ACTION}")
    logger.info("=" * 50)

    handler = InboxHandler()
    observer = Observer()
    observer.schedule(handler, str(INBOX), recursive=False)
    observer.start()

    log_action("watcher_started", {"watching": str(INBOX)})

    try:
        while True:
            time.sleep(CHECK_INTERVAL)
    except KeyboardInterrupt:
        logger.info("Shutting down watcher...")
        observer.stop()
        log_action("watcher_stopped", {"reason": "keyboard_interrupt"})

    observer.join()
    logger.info("Watcher stopped.")


if __name__ == "__main__":
    main()
