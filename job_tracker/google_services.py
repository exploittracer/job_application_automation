import logging
from datetime import datetime, timezone
import gspread
from google.oauth2.service_account import Credentials
from google.oauth2.credentials import Credentials as UserCredentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from . import config
from .schemas import APPLICATION_HEADERS, EMAIL_HEADERS, DASHBOARD_ROWS

log = logging.getLogger(__name__)
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
SHEETS_SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

def get_gmail_service():
    creds = None
    try:
        creds = UserCredentials.from_authorized_user_file(config.GMAIL_TOKEN_FILE, GMAIL_SCOPES)
    except Exception:
        creds = None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                config.GMAIL_CLIENT_SECRET_FILE, GMAIL_SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open(config.GMAIL_TOKEN_FILE, "w", encoding="utf-8") as token:
            token.write(creds.to_json())
    return build("gmail", "v1", credentials=creds, cache_discovery=False)

def get_spreadsheet():
    creds = Credentials.from_service_account_file(
        config.SERVICE_ACCOUNT_FILE, scopes=SHEETS_SCOPES
    )
    client = gspread.authorize(creds)
    return client.open_by_key(config.SHEET_ID)

def get_or_create_worksheet(book, title, headers=None, rows=1000, cols=30):
    try:
        ws = book.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = book.add_worksheet(title=title, rows=rows, cols=cols)
    if headers and ws.row_values(1) != headers:
        if not ws.get_all_values():
            ws.append_row(headers)
        elif ws.row_values(1) != headers:
            raise RuntimeError(f"Header mismatch in worksheet '{title}'. Do not reorder columns manually.")
    return ws

def initialize_sheets():
    book = get_spreadsheet()
    dashboard = get_or_create_worksheet(book, "Dashboard", rows=100, cols=10)
    applications = get_or_create_worksheet(book, "Applications", APPLICATION_HEADERS)
    email_log = get_or_create_worksheet(book, "Email Log", EMAIL_HEADERS)
    if not dashboard.get_all_values():
        dashboard.update(range_name="A1:B26", values=DASHBOARD_ROWS, value_input_option="USER_ENTERED")
    elif dashboard.acell("A1").value != "JOB APPLICATION TRACKER":
        dashboard.update(range_name="A1:B26", values=DASHBOARD_ROWS, value_input_option="USER_ENTERED")
    return book, dashboard, applications, email_log

def find_row_by_value(ws, column_number, value):
    if not value:
        return None
    try:
        cell = ws.find(str(value), in_column=column_number)
        return cell.row
    except gspread.exceptions.CellNotFound:
        return None

def gmail_message_exists(email_log, message_id):
    return find_row_by_value(email_log, 2, message_id) is not None

def update_or_append_application(ws, record):
    # First match by Gmail thread, then normalized company + job title.
    row = find_row_by_value(ws, 15, record.get("thread_id"))
    company = (record.get("company_name") or "").strip().casefold()
    title = (record.get("job_title") or "").strip().casefold()
    if row is None and company and title:
        all_rows = ws.get_all_records()
        for idx, existing in enumerate(all_rows, start=2):
            if (str(existing.get("Company", "")).strip().casefold() == company and
                str(existing.get("Job Title", "")).strip().casefold() == title):
                row = idx
                break

    now = record.get("received_at", "")
    status = record.get("application_status") or "Needs Review"
    confidence = record.get("confidence", "Low")
    if row:
        existing = ws.row_values(row)
        # Never let low-confidence or older information downgrade the current status.
        current_status = existing[8] if len(existing) >= 9 else ""
        safe_status = status
        if confidence == "Low" or status == "Needs Review":
            safe_status = current_status or "Applied"
        values = [
            existing[0] if len(existing) > 0 and existing[0] else record["application_id"],
            record.get("company_name") or (existing[1] if len(existing)>1 else ""),
            record.get("job_title") or (existing[2] if len(existing)>2 else ""),
            record.get("platform") or (existing[3] if len(existing)>3 else ""),
            record.get("job_url") or (existing[4] if len(existing)>4 else ""),
            record.get("location") or (existing[5] if len(existing)>5 else ""),
            record.get("employment_type") or (existing[6] if len(existing)>6 else ""),
            existing[7] if len(existing)>7 and existing[7] else now[:10],
            safe_status,
            now,
            record.get("next_action") or (existing[10] if len(existing)>10 else ""),
            existing[11] if len(existing)>11 else "",
            record.get("interview_date") or (existing[12] if len(existing)>12 else ""),
            record.get("recruiter_name") or (existing[13] if len(existing)>13 else ""),
            record.get("thread_id") or (existing[14] if len(existing)>14 else ""),
            record.get("subject", ""),
            record.get("summary", ""),
            existing[17] if len(existing)>17 else "",
            record.get("message_id", "")
        ]
        ws.update(range_name=f"A{row}:S{row}", values=[values], value_input_option="USER_ENTERED")
        return values[0], row, "Updated"
    app_id = record["application_id"]
    values = [
        app_id, record.get("company_name",""), record.get("job_title",""),
        record.get("platform",""), record.get("job_url",""), record.get("location",""),
        record.get("employment_type",""), now[:10], status, now,
        record.get("next_action",""), "", record.get("interview_date",""),
        record.get("recruiter_name",""), record.get("thread_id",""),
        record.get("subject",""), record.get("summary",""), "", record.get("message_id","")
    ]
    ws.append_row(values, value_input_option="USER_ENTERED")
    return app_id, len(ws.get_all_values()), "Created"

def append_email_log(ws, record, app_id, processing_status="Processed", review_note=""):
    values = [
        record.get("message_id",""), record.get("message_id",""), record.get("thread_id",""),
        record.get("received_at",""), record.get("from_name",""), record.get("from_email",""),
        record.get("to",""), record.get("subject",""), record.get("platform",""),
        record.get("company_name",""), record.get("job_title",""),
        record.get("email_category",""), record.get("application_status",""),
        record.get("interview_date",""), record.get("deadline_date",""),
        record.get("job_url",""), record.get("location",""), record.get("summary",""),
        f"https://mail.google.com/mail/u/0/#all/{record.get('thread_id','')}",
        app_id, processing_status, record.get("confidence","Low"), review_note
    ]
    ws.append_row(values, value_input_option="USER_ENTERED")

def list_message_ids(service, after_epoch, max_results):
    response = service.users().messages().list(
        userId="me", q=f"after:{after_epoch} -in:spam -in:trash",
        maxResults=max_results
    ).execute()
    ids = [item["id"] for item in response.get("messages", [])]
    while response.get("nextPageToken") and len(ids) < max_results:
        response = service.users().messages().list(
            userId="me", q=f"after:{after_epoch} -in:spam -in:trash",
            maxResults=min(100, max_results-len(ids)),
            pageToken=response["nextPageToken"]
        ).execute()
        ids.extend(item["id"] for item in response.get("messages", []))
    return ids[:max_results]

def get_message(service, message_id):
    return service.users().messages().get(
        userId="me", id=message_id, format="full"
    ).execute()
