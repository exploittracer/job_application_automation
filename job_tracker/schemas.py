APPLICATION_HEADERS = [
    "Application ID", "Company", "Job Title", "Platform", "Job URL", "Location",
    "Employment Type", "Date Applied", "Current Status", "Last Update", "Next Action",
    "Follow-up Date", "Interview Date", "Contact / Recruiter", "Email Thread ID",
    "Latest Email Subject", "Latest Email Snippet", "Notes", "Last Gmail Message ID"
]

EMAIL_HEADERS = [
    "Email ID", "Gmail Message ID", "Gmail Thread ID", "Received At", "From Name",
    "From Email", "To", "Subject", "Platform", "Company", "Job Title",
    "Email Category", "Extracted Status", "Interview Date", "Response / Deadline Date",
    "Job URL", "Location", "Email Snippet", "Gmail Link", "Application ID",
    "Processing Status", "Extraction Confidence", "Manual Review Notes"
]

STATUSES = [
    "To Apply", "Applied", "Application Received", "Assessment",
    "Interview Scheduled", "Interviewed", "Final Interview", "Offer Received",
    "Hired", "Rejected", "Withdrawn", "On Hold", "No Response"
]

DASHBOARD_ROWS = [
    ["JOB APPLICATION TRACKER"],
    ["Automatically updated from Gmail using Python + Ollama"],
    [],
    ["Metric", "Value"],
    ["Total Applications", '=COUNTA(Applications!A2:A)'],
    ["Active Applications", '=COUNTIFS(Applications!A2:A,"<>",Applications!I2:I,"<>Rejected",Applications!I2:I,"<>Withdrawn",Applications!I2:I,"<>Hired")'],
    ["Interview Stage", '=COUNTIF(Applications!I2:I,"Interview*")+COUNTIF(Applications!I2:I,"Final Interview")'],
    ["Offers / Hired", '=COUNTIF(Applications!I2:I,"Offer Received")+COUNTIF(Applications!I2:I,"Hired")'],
    ["Rejected", '=COUNTIF(Applications!I2:I,"Rejected")'],
    ["Needs Review Emails", '=COUNTIF(\'Email Log\'!U2:U,"Needs Review")'],
    [],
    ["Status", "Count"],
    ["To Apply", '=COUNTIF(Applications!I2:I,A13)'],
    ["Applied", '=COUNTIF(Applications!I2:I,A14)'],
    ["Application Received", '=COUNTIF(Applications!I2:I,A15)'],
    ["Assessment", '=COUNTIF(Applications!I2:I,A16)'],
    ["Interview Scheduled", '=COUNTIF(Applications!I2:I,A17)'],
    ["Interviewed", '=COUNTIF(Applications!I2:I,A18)'],
    ["Final Interview", '=COUNTIF(Applications!I2:I,A19)'],
    ["Offer Received", '=COUNTIF(Applications!I2:I,A20)'],
    ["Hired", '=COUNTIF(Applications!I2:I,A21)'],
    ["Rejected", '=COUNTIF(Applications!I2:I,A22)'],
    ["Withdrawn", '=COUNTIF(Applications!I2:I,A23)'],
    ["On Hold", '=COUNTIF(Applications!I2:I,A24)'],
    ["No Response", '=COUNTIF(Applications!I2:I,A25)'],
]
