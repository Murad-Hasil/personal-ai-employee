"""gmail_tool.py — Gmail send_email tool implementation (Phase 2).

Provides send_email_reply() and get_gmail_service() for use by actions.py.
Registered as a Claude tool via SEND_EMAIL_TOOL constant.
"""
import base64
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://mail.google.com/"]

SEND_EMAIL_TOOL = {
    "name": "send_email",
    "description": "Send an email reply on behalf of the business owner via Gmail.",
    "input_schema": {
        "type": "object",
        "properties": {
            "to": {
                "type": "string",
                "description": "Recipient email address",
            },
            "subject": {
                "type": "string",
                "description": "Email subject line",
            },
            "body": {
                "type": "string",
                "description": "Plain-text email body",
            },
            "thread_id": {
                "type": "string",
                "description": "Gmail thread ID for reply threading (optional)",
            },
        },
        "required": ["to", "subject", "body"],
    },
}


def get_gmail_service(credentials_path: str, token_path: str):
    """Build and return an authenticated Gmail API service."""
    creds = None
    token = Path(token_path)
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("gmail", "v1", credentials=creds)


def send_email_reply(
    service,
    to: str,
    subject: str,
    body: str,
    thread_id: str | None = None,
) -> dict:
    """Send an email via Gmail API.

    Returns {"status": "success", "message_id": str} or
            {"status": "failed", "error": str}.
    NEVER raises — caller checks status field.
    """
    try:
        msg = MIMEText(body)
        msg["to"] = to
        msg["subject"] = subject
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
        body_dict: dict = {"raw": raw}
        if thread_id:
            body_dict["threadId"] = thread_id
        result = service.users().messages().send(
            userId="me", body=body_dict
        ).execute()
        return {"status": "success", "message_id": result.get("id", "")}
    except (HttpError, RefreshError) as exc:
        return {"status": "failed", "error": str(exc)}
