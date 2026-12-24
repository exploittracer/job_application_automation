import json
import logging
import requests
from email.utils import parsedate_to_datetime
from . import config

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You classify recruitment emails for a job application tracker.
Return one JSON object only. Do not use markdown fences. Never invent missing values.
Set null for unknown fields. Only mark is_relevant=true for an email about a specific
job application or its progress, such as confirmation, assessment, interview, offer,
rejection, or recruiter follow-up. Generic job alerts/newsletters are not application
updates. Distinguish the employer from the job platform.
Allowed application_status values: Applied, Application Received, Assessment,
Interview Scheduled, Interviewed, Final Interview, Offer Received, Hired, Rejected,
Withdrawn, On Hold, No Response, Needs Review.
Allowed email_category values: Application Confirmation, Application Update,
Assessment Invitation, Interview Invitation, Interview Reschedule, Interview Feedback,
Offer, Rejection, Recruiter Follow-up, Other.
confidence must be High, Medium, or Low."""

def extract_email_data(subject, sender, body, received_at):
    payload = {
        "model": config.OLLAMA_MODEL,
        "stream": False,
        "format": "json",
        "messages": 
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user", "content": f"""Extract these fields:
                    is_relevant, platform, company_name, job_title, location, employment_type,
                    email_category, application_status, interview_date, deadline_date, job_url,
                    recruiter_name, recruiter_email, summary, next_action, confidence.
                    Use YYYY-MM-DD for dates when year is known; otherwise null.
                    EMAIL RECEIVED: {received_at}
                    SENDER: {sender}
                    SUBJECT: {subject}
                    BODY: {body[:18000]}"""
                }
            ],
        "options": {"temperature": 0}
    }
    response = requests.post(
        f"{config.OLLAMA_BASE_URL}/api/chat",
        json=payload,
        timeout=config.OLLAMA_TIMEOUT
    )
    response.raise_for_status()
    content = response.json()["message"]["content"]
    data = json.loads(content)
    return data
