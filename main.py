import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from apscheduler.schedulers.blocking import BlockingScheduler
from job_tracker import config
from job_tracker.google_services import (
    get_gmail_service, initialize_sheets, list_message_ids
)
from job_tracker.processor import process_message

STATE_FILE = Path("runtime_state.json")

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("job_tracker.log", encoding="utf-8")]
)
log = logging.getLogger("job_tracker")

def get_after_epoch():
    if STATE_FILE.exists():
        try:
            state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            # Two-day overlap protects against delayed processing; duplicates are deduplicated in Sheets.
            last = datetime.fromisoformat(state["last_successful_run"])
            return int((last - timedelta(days=2)).timestamp())
        except Exception:
            log.warning("Could not read saved state; using initial lookback.")
    return int((datetime.now(timezone.utc) - timedelta(days=config.INITIAL_LOOKBACK_DAYS)).timestamp())

def save_state():
    STATE_FILE.write_text(json.dumps({
        "last_successful_run": datetime.now(timezone.utc).isoformat()
    }, indent=2), encoding="utf-8")

def run_once():
    log.info("Starting Gmail scan.")
    service = get_gmail_service()
    _, _, applications_ws, email_log_ws = initialize_sheets()
    after_epoch = get_after_epoch()
    ids = list_message_ids(service, after_epoch, config.MAX_EMAILS_PER_RUN)
    log.info("Found %d candidate emails.", len(ids))
    counts = {"processed": 0, "needs_review": 0, "ignored": 0, "duplicate": 0, "error": 0}
    # Gmail list order is newest-first; process oldest first.
    for message_id in reversed(ids):
        try:
            result = process_message(service, message_id, applications_ws, email_log_ws)
            counts[result] = counts.get(result, 0) + 1
        except Exception:
            log.exception("Failed to process Gmail message %s", message_id)
            counts["error"] += 1
    # Only advance the scan checkpoint if the run completed its loop.
    if counts["error"] == 0:
        save_state()
    log.info("Run complete: %s", counts)

def main():
    run_once()
    scheduler = BlockingScheduler(timezone="Asia/Manila")
    scheduler.add_job(
        run_once, "interval", minutes=config.POLL_INTERVAL_MINUTES,
        max_instances=1, coalesce=True
    )
    log.info("Scheduler started; polling every %s minutes.", config.POLL_INTERVAL_MINUTES)
    scheduler.start()

if __name__ == "__main__":
    main()
