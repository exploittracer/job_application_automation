import hashlib
import logging
import re
from email.utils import parseaddr
from .gmail_parser import parse_gmail_message
from .ollama_client import extract_email_data
from .google_services import (
    gmail_message_exists, update_or_append_application, append_email_log
)

log = logging.getLogger(__name__)

def make_application_id(company, title, platform):
    raw = "|".join([
        (company or "unknown").strip().casefold(),
        (title or "unknown").strip().casefold(),
        (platform or "other").strip().casefold()
    ])
    slug = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")[:65]
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8]
    return f"{slug}-{digest}"

def process_message(service, message_id, applications_ws, email_log_ws):
    if gmail_message_exists(email_log_ws, message_id):
        log.info("Already processed: %s", message_id)
        return "duplicate"

    message = service.users().messages().get(
        userId="me", id=message_id, format="full"
    ).execute()
    raw = parse_gmail_message(message)
    from_name, from_email = parseaddr(raw["from"])

    ai = extract_email_data(
        raw["subject"], raw["from"], raw["body"], raw["received_at"]
    )
    if not ai.get("is_relevant", False):
        log.info("Not a job application update: %s", raw["subject"])
        return "ignored"

    record = {
        **ai,
        "message_id": raw["message_id"],
        "thread_id": raw["thread_id"],
        "subject": raw["subject"],
        "received_at": raw["received_at"],
        "from_name": from_name,
        "from_email": from_email,
        "to": raw["to"],
    }
    company = record.get("company_name") or ""
    title = record.get("job_title") or ""
    platform = record.get("platform") or "Other"
    record["application_id"] = make_application_id(company, title, platform)

    review = not company or not title or record.get("confidence") == "Low"
    if review:
        record["application_status"] = record.get("application_status") or "Needs Review"
        app_id = ""
        append_email_log(email_log_ws, record, app_id, "Needs Review",
                         "Missing company/job title or low AI confidence; verify manually.")
        return "needs_review"

    app_id, row, action = update_or_append_application(applications_ws, record)
    append_email_log(email_log_ws, record, app_id, "Processed")
    log.info("%s application %s at row %s", action, app_id, row)
    return "processed"
