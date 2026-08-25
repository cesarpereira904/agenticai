import json
import time

import requests
from sqlalchemy.orm import Session

from app.db.models import Connection, ConnectionCredential
from app.services.credentials import decrypt_credentials, encrypt_credentials


GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


def _get_gmail_connection(db: Session, connection_id: int) -> tuple[Connection, ConnectionCredential]:
    connection = (
        db.query(Connection)
        .filter(
            Connection.id == connection_id,
            Connection.connector_type == "gmail",
            Connection.status == "connected",
        )
        .first()
    )

    if connection is None:
        raise ValueError("Connected Gmail account not found")

    credential = (
        db.query(ConnectionCredential)
        .filter(
            ConnectionCredential.connection_id == connection.id
        )
        .first()
    )

    if credential is None:
        raise ValueError("Gmail credentials not found")

    return connection, credential


def _refresh_access_token(
    db: Session,
    credential: ConnectionCredential,
    credentials: dict,
) -> str:
    refresh_token = credentials.get("refresh_token")

    if not refresh_token:
        raise ValueError("Gmail refresh token is missing")

    import os

    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")

    if not client_id or not client_secret:
        raise RuntimeError("Google OAuth credentials are not configured")

    response = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    )

    if not response.ok:
        raise ValueError("Unable to refresh Gmail access token")

    refreshed = response.json()
    access_token = refreshed.get("access_token")

    if not access_token:
        raise ValueError("Google did not return a new access token")

    credentials["access_token"] = access_token

    if refreshed.get("expires_in"):
        credentials["expires_at"] = int(time.time()) + int(
            refreshed["expires_in"]
        )

    credential.encrypted_data = encrypt_credentials(
        json.dumps(credentials)
    )

    db.commit()

    return access_token


def _get_access_token(
    db: Session,
    credential: ConnectionCredential,
) -> str:
    credentials = json.loads(
        decrypt_credentials(credential.encrypted_data)
    )

    access_token = credentials.get("access_token")
    expires_at = credentials.get("expires_at", 0)

    if not access_token or int(expires_at or 0) <= int(time.time()) + 60:
        access_token = _refresh_access_token(
            db,
            credential,
            credentials,
        )

    return access_token


def _gmail_request(
    db: Session,
    credential: ConnectionCredential,
    path: str,
    params: dict | None = None,
):
    access_token = _get_access_token(db, credential)

    response = requests.get(
        f"{GMAIL_API_BASE}{path}",
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        params=params,
        timeout=30,
    )

    if response.status_code == 401:
        credentials = json.loads(
            decrypt_credentials(credential.encrypted_data)
        )

        access_token = _refresh_access_token(
            db,
            credential,
            credentials,
        )

        response = requests.get(
            f"{GMAIL_API_BASE}{path}",
            headers={
                "Authorization": f"Bearer {access_token}",
            },
            params=params,
            timeout=30,
        )

    if not response.ok:
        raise ValueError(
            f"Gmail API request failed: {response.status_code}"
        )

    return response.json()


def _header(headers: list[dict], name: str) -> str:
    name = name.lower()

    for header in headers:
        if header.get("name", "").lower() == name:
            return header.get("value", "")

    return ""


def _decode_body(payload: dict) -> str:
    import base64

    def decode_part(part: dict) -> str:
        body = part.get("body", {})
        data = body.get("data")

        if data:
            try:
                return base64.urlsafe_b64decode(
                    data + "=" * (-len(data) % 4)
                ).decode("utf-8", errors="replace")
            except Exception:
                return ""

        return ""

    parts = payload.get("parts", [])

    for part in parts:
        if part.get("mimeType") == "text/plain":
            text = decode_part(part)

            if text:
                return text

    for part in parts:
        if part.get("mimeType") == "text/html":
            text = decode_part(part)

            if text:
                return text

    return decode_part(payload)


def get_emails(
    db: Session,
    connection_id: int,
    max_emails: int = 20,
    after_timestamp: int | None = None,
) -> dict:
    if max_emails < 1:
        raise ValueError("max_emails must be greater than zero")

    max_emails = min(max_emails, 100)

    _, credential = _get_gmail_connection(
        db,
        connection_id,
    )

    query = None

    if after_timestamp:
        query = f"after:{after_timestamp}"

    messages = []
    page_token = None

    while len(messages) < max_emails:
        remaining = max_emails - len(messages)

        params = {
            "maxResults": min(remaining, 100),
        }

        if page_token:
            params["pageToken"] = page_token

        if query:
            params["q"] = query

        data = _gmail_request(
            db,
            credential,
            "/users/me/messages",
            params,
        )

        for message in data.get("messages", []):
            message_id = message.get("id")

            if not message_id:
                continue

            detail = _gmail_request(
                db,
                credential,
                f"/users/me/messages/{message_id}",
                {
                    "format": "full",
                },
            )

            payload = detail.get("payload", {})
            headers = payload.get("headers", [])

            messages.append({
                "id": detail.get("id"),
                "thread_id": detail.get("threadId"),
                "from": _header(headers, "From"),
                "to": _header(headers, "To"),
                "subject": _header(headers, "Subject"),
                "date": _header(headers, "Date"),
                "body": _decode_body(payload),
            })

            if len(messages) >= max_emails:
                break

        page_token = data.get("nextPageToken")

        if not page_token:
            break

    return {
        "emails": messages,
        "count": len(messages),
    }
