import base64
from datetime import datetime, timezone

def _decode_part(data):
    if not data:
        return ""
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")

def _walk_parts(payload):
    texts = []
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        texts.append(_decode_part(payload["body"]["data"]))
    for part in payload.get("parts", []) or []:
        texts.extend(_walk_parts(part))
    return texts

def parse_gmail_message(message):
    payload = message.get("payload", {})
    headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
    body = "\n".join(_walk_parts(payload))
    if not body:
        body = payload.get("snippet", "")
    internal_ms = int(message.get("internalDate", "0"))
    received = datetime.fromtimestamp(internal_ms / 1000, tz=timezone.utc).astimezone()
    sender = headers.get("from", "")
    return {
        "message_id": message["id"],
        "thread_id": message.get("threadId", ""),
        "subject": headers.get("subject", "(no subject)"),
        "from": sender,
        "to": headers.get("to", ""),
        "body": body,
        "received_at": received.strftime("%Y-%m-%d %H:%M:%S"),
        "snippet": message.get("snippet", "")
    }
