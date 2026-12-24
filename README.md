# Local Job Application Tracker (Python + Ollama + Gmail + Google Sheets)

A local Python automation that monitors Gmail, uses Ollama to classify and extract recruitment email details, and stores records in Google Sheets.

## Architecture

- Gmail API: read-only access to your inbox.
- Python: polling, parsing, deduplication, matching, and scheduling.
- Ollama: local AI extraction.
- Google Sheets API: persistent cloud database and dashboard.
- Local JSON state + log: polling checkpoint and diagnostics only.

## 1. Requirements

- Python 3.11+
- Ollama installed and running
- Google account with Gmail and Google Sheets
- Google Cloud project with Gmail API and Google Sheets API enabled

## 2. Install Ollama model

For a modest computer, start with:

```bash
ollama pull qwen2.5:3b
ollama run qwen2.5:3b
```

Keep Ollama running. You can later test `qwen2.5:7b` if your RAM and available disk space allow it. Change `OLLAMA_MODEL` in `.env` accordingly.

Check the local API:

```bash
curl http://localhost:11434/api/tags
```

## 3. Configure Google APIs

### Gmail OAuth (read-only)

1. Open Google Cloud Console: https://console.cloud.google.com/
2. Create/select a project.
3. Enable **Gmail API** and **Google Sheets API**.
4. Configure the OAuth consent screen.
5. Create an OAuth Client ID with application type **Desktop app**.
6. Download the client JSON and save it in this project folder as `credentials.json`.
7. On first run, a browser window will open so you can authorize Gmail read-only access.

### Google Sheets service account

1. In Google Cloud Console, create a service account.
2. Create and download a JSON key; save it as `service_account.json`.
3. Copy the service account email address.
4. Create a blank Google Sheet and share it with that service account email as **Editor**.
5. Copy the spreadsheet ID from its URL.

Gmail OAuth and the Sheets service account are intentionally separate. The Gmail token is local; the service account can access only spreadsheets explicitly shared with it.

## 4. Configure project

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set `GOOGLE_SHEET_ID`. Confirm the credential filenames and Ollama model.

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## 5. Run

```bash
python main.py
```

On first run:
- Google Sheets tabs and headers are created if missing.
- Dashboard formulas are initialized.
- Gmail OAuth opens in your browser.
- The program scans the initial lookback period.
- It then polls Gmail at the configured interval.

Stop with Ctrl+C.

## 6. Google Sheets tabs

- Dashboard: formula-driven counts and status summary.
- Applications: one row per job application.
- Email Log: one row per relevant Gmail message.

The script creates these tabs and headers automatically. The dashboard formulas are basic; you can add charts and formatting directly in Google Sheets.

## 7. Important behavior and limitations

- The Gmail query scans messages after a timestamp with a two-day overlap. Message IDs in Email Log prevent duplicate writes.
- Initial scan uses `INITIAL_LOOKBACK_DAYS`.
- AI extraction is not guaranteed. Low-confidence or incomplete messages are sent to `Needs Review`.
- Matching uses Gmail thread ID first, then exact normalized company + job title. Similar job titles at the same company may need manual review.
- This starter version does not send emails, apply to jobs, or delete messages.
- It does not automatically infer rejection or "no response" from silence.
- The application status should be reviewed before relying on it for decisions.
- Avoid sharing the Google Sheet publicly. Store only useful snippets, not unnecessary sensitive email content.

## 8. Suggested improvements for a production version

1. Add a Gmail label allowlist and configurable sender/domain rules.
2. Add a review queue and manual correction workflow.
3. Add stronger matching using job URL, recruiter, and company aliases.
4. Add retry/backoff and a local SQLite outbox for reliable writes.
5. Add daily follow-up reminders.
6. Add a status transition policy so stale emails cannot overwrite newer statuses.
7. Add unit tests and structured JSON logs.

## Troubleshooting

- `Connection refused` from Ollama: start Ollama and verify `http://localhost:11434`.
- Google Sheets permission error: share the target sheet with the service account email.
- Gmail authorization issue: check OAuth client type, enabled Gmail API, and consent screen configuration.
- Missing package: activate the virtual environment and run `pip install -r requirements.txt`.
