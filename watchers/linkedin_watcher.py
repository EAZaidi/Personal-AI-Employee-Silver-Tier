"""
LinkedIn Watcher — Silver Tier
================================
A schedule-based watcher that triggers LinkedIn post creation on configured days.

Unlike the Gmail watcher which reacts to external events, the LinkedIn watcher
is a proactive scheduler. On the configured posting days and time, it creates
a Needs_Action item that tells Claude to run the post-linkedin skill.

Default schedule: Monday, Wednesday, Friday at 9:00 AM local time.
Customize via environment variables (see below).

Environment variables (in .env at project root):
  LINKEDIN_POST_DAYS   = MON,WED,FRI       (days to post, comma-separated)
  LINKEDIN_POST_HOUR   = 9                 (hour to trigger, 0-23, local time)
  LINKEDIN_CHECK_INTERVAL = 1800           (seconds between schedule checks, default 30 min)

Usage:
  uv run python watchers/linkedin_watcher.py
"""

import json
import logging
import os
import time
from datetime import date, datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
VAULT_PATH = PROJECT_ROOT / "AI_Employee_Vault"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
DONE = VAULT_PATH / "Done"
LOGS = VAULT_PATH / "Logs"

# Posting schedule
_DAYS_RAW = os.getenv("LINKEDIN_POST_DAYS", "MON,WED,FRI").upper()
_DAY_MAP = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4, "SAT": 5, "SUN": 6}
POST_DAYS: set[int] = {
    _DAY_MAP[d.strip()]
    for d in _DAYS_RAW.split(",")
    if d.strip() in _DAY_MAP
}

POST_HOUR = int(os.getenv("LINKEDIN_POST_HOUR", "9"))
CHECK_INTERVAL = int(os.getenv("LINKEDIN_CHECK_INTERVAL", "1800"))  # 30 min


# ---------------------------------------------------------------------------
# Logging (same pattern as other watchers)
# ---------------------------------------------------------------------------
def setup_logging() -> logging.Logger:
    logger = logging.getLogger("LinkedInWatcher")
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
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log_file = LOGS / f"{today}.json"
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action_type": action_type,
        "actor": "linkedin_watcher",
        **details,
    }
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


# ---------------------------------------------------------------------------
# Post deduplication — check if already posted today
# ---------------------------------------------------------------------------
def already_posted_today() -> bool:
    """
    Returns True if a LinkedIn post was already triggered today.
    Checks both Needs_Action (pending) and Done (completed) for today's date.
    """
    today_str = date.today().isoformat()

    # Check Needs_Action (triggered but not yet posted)
    for f in NEEDS_ACTION.glob("LINKEDIN_POST_SCHEDULED_*.md"):
        if today_str in f.name:
            return True

    # Check Done (already posted)
    for f in DONE.glob("LINKEDIN_POST_*.md"):
        if today_str in f.name or today_str.replace("-", "") in f.name:
            return True

    # Also check Pending_Approval for drafted posts today
    pending = VAULT_PATH / "Pending_Approval"
    for f in pending.glob("LINKEDIN_POST_*.md"):
        if today_str in f.name or today_str.replace("-", "") in f.name:
            return True

    return False


# ---------------------------------------------------------------------------
# Action file creation
# ---------------------------------------------------------------------------
def create_post_trigger() -> Path:
    """Create a Needs_Action file that tells Claude to run post-linkedin."""
    now = datetime.now(timezone.utc)
    timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"LINKEDIN_POST_SCHEDULED_{timestamp}.md"

    day_name = now.strftime("%A")  # e.g., "Monday"
    day_names = sorted(
        [d for d, n in _DAY_MAP.items() if n in POST_DAYS],
        key=lambda d: _DAY_MAP[d],
    )
    schedule_str = ", ".join(day_names)

    content = f"""---
type: linkedin_scheduled_post
created: {now.isoformat()}
priority: medium
status: pending
schedule: {schedule_str} at {POST_HOUR:02d}:00
---

## Scheduled LinkedIn Post — {day_name}

It's a LinkedIn posting day ({day_name}). Time to promote the business.

## What to Do

Run the **post-linkedin** skill to:
1. Read current business context from Business_Goals.md and recent activity
2. Draft a compelling LinkedIn post
3. Create a human-in-the-loop approval request in Pending_Approval/
4. Post when you approve it

## Context
- Today: {now.strftime("%Y-%m-%d %H:%M UTC")}
- Posting schedule: {schedule_str} at {POST_HOUR:02d}:00

## Next Step
Invoke: `post-linkedin`
"""

    filepath = NEEDS_ACTION / filename
    filepath.write_text(content, encoding="utf-8")
    logger.info(f"LinkedIn post trigger created: {filename}")
    return filepath


# ---------------------------------------------------------------------------
# Schedule checker
# ---------------------------------------------------------------------------
def should_post_now() -> bool:
    """
    Returns True if:
    - Today is a configured posting day (e.g., Mon/Wed/Fri)
    - The current local hour matches POST_HOUR
    - No post has been triggered or completed today yet
    """
    now_local = datetime.now()  # local time for schedule
    is_post_day = now_local.weekday() in POST_DAYS
    is_post_hour = now_local.hour == POST_HOUR

    if not is_post_day:
        return False
    if not is_post_hour:
        return False
    if already_posted_today():
        return False
    return True


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
def main() -> None:
    NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
    DONE.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)

    day_names = [d for d, n in _DAY_MAP.items() if n in POST_DAYS]
    day_display = ", ".join(sorted(day_names, key=lambda d: _DAY_MAP[d]))

    logger.info("=" * 55)
    logger.info("AI Employee - LinkedIn Watcher (Silver Tier)")
    logger.info(f"Post days:  {day_display}")
    logger.info(f"Post hour:  {POST_HOUR:02d}:00 (local time)")
    logger.info(f"Check every: {CHECK_INTERVAL}s ({CHECK_INTERVAL // 60} min)")
    logger.info(f"Output:     {NEEDS_ACTION}")
    logger.info("=" * 55)

    log_action(
        "watcher_started",
        {
            "post_days": day_display,
            "post_hour": POST_HOUR,
            "check_interval": CHECK_INTERVAL,
        },
    )

    try:
        while True:
            if should_post_now():
                trigger = create_post_trigger()
                log_action(
                    "linkedin_post_triggered",
                    {"trigger_file": trigger.name},
                )
            else:
                now_local = datetime.now()
                logger.debug(
                    f"No post needed. "
                    f"Day: {now_local.strftime('%A')} (post days: {day_display}), "
                    f"Hour: {now_local.hour} (post hour: {POST_HOUR})"
                )

            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        logger.info("Shutting down LinkedIn watcher...")
        log_action("watcher_stopped", {"reason": "keyboard_interrupt"})

    logger.info("LinkedIn watcher stopped.")


if __name__ == "__main__":
    main()
