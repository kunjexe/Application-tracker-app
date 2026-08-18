"""
Thin wrapper around the Gmail API: OAuth2 flow + fetching message content.
Kept separate from the AI logic (ai_extraction.py) and the orchestration
(sync_service.py) so each piece is independently testable.
"""
import base64
from datetime import datetime, timezone

from django.conf import settings
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import os

# oauthlib refuses to complete the OAuth token exchange over plain HTTP,
# even for localhost, since OAuth2 normally requires HTTPS end-to-end.
# This is fine for local dev (Google's own servers are still HTTPS - only
# the localhost redirect leg is HTTP), but must never be set in production.
if settings.DEBUG:
    os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def build_oauth_flow(redirect_uri: str) -> Flow:
    """Read-only scope only - this app never sends email or modifies the
    mailbox, it only reads messages to classify them."""
    return Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=SCOPES,
        redirect_uri=redirect_uri,
    )


def credentials_from_account(account) -> Credentials:
    return Credentials(
        token=account.access_token,
        refresh_token=account.refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.GOOGLE_OAUTH_CLIENT_ID,
        client_secret=settings.GOOGLE_OAUTH_CLIENT_SECRET,
        scopes=SCOPES,
    )


def get_gmail_service(account):
    creds = credentials_from_account(account)
    return build("gmail", "v1", credentials=creds)


def list_new_message_ids(service, after_timestamp: datetime | None, max_results: int = 50) -> list[str]:
    """List message IDs newer than the last sync. Uses Gmail's search query
    syntax rather than the history API for simplicity - trades a bit of
    efficiency for much simpler, more debuggable code."""
    query = "category:primary"
    if after_timestamp:
        query += f" after:{int(after_timestamp.timestamp())}"

    results = service.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
    return [m["id"] for m in results.get("messages", [])]


def get_message_content(service, message_id: str) -> dict:
    """Fetch a single message and extract subject, sender, date, and a
    plain-text body snippet suitable for feeding to the AI classifier."""
    msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()

    headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
    body_text = _extract_plain_text(msg["payload"])

    return {
        "id": message_id,
        "subject": headers.get("Subject", ""),
        "sender": headers.get("From", ""),
        "date": headers.get("Date", ""),
        "snippet": msg.get("snippet", ""),
        "body": body_text[:3000],  # cap length fed to the AI to control cost
    }


def _extract_plain_text(payload: dict) -> str:
    if payload.get("mimeType") == "text/plain" and "data" in payload.get("body", {}):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")

    for part in payload.get("parts", []):
        text = _extract_plain_text(part)
        if text:
            return text
    return ""
