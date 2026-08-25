import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import requests

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import Connection, ConnectionCredential, OAuthState
from app.services.credentials import encrypt_credentials


router = APIRouter(
    prefix="/connections",
    tags=["connections"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ConnectionCreate(BaseModel):
    connector_type: str
    display_name: str
    status: str = "disconnected"
    metadata: dict = {}


def serialize_connection(connection: Connection):
    try:
        metadata = json.loads(connection.connection_metadata)
    except (TypeError, json.JSONDecodeError):
        metadata = {}

    return {
        "id": connection.id,
        "connector_type": connection.connector_type,
        "display_name": connection.display_name,
        "status": connection.status,
        "metadata": metadata,
    }


@router.get("")
def list_connections(
    db: Session = Depends(get_db),
):
    connections = (
        db.query(Connection)
        .order_by(Connection.id.desc())
        .all()
    )

    return [
        serialize_connection(connection)
        for connection in connections
    ]


@router.post("")
def create_connection(
    payload: ConnectionCreate,
    db: Session = Depends(get_db),
):
    connection = Connection(
        connector_type=payload.connector_type,
        display_name=payload.display_name,
        status=payload.status,
        connection_metadata=json.dumps(payload.metadata),
    )

    db.add(connection)
    db.commit()
    db.refresh(connection)

    return serialize_connection(connection)


GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
]

GOOGLE_AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


@router.get("/gmail/authorize")
def gmail_authorize():
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")

    if not client_id or not redirect_uri:
        raise HTTPException(
            status_code=500,
            detail="Google OAuth is not configured",
        )

    state = secrets.token_urlsafe(32)

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    db = SessionLocal()
    try:
        db.add(
            OAuthState(
                state=state,
                connector_type="gmail",
                expires_at=expires_at.isoformat(),
                used=False,
            )
        )
        db.commit()
    finally:
        db.close()

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(GMAIL_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }

    return RedirectResponse(
        f"{GOOGLE_AUTHORIZATION_URL}?{urlencode(params)}"
    )


@router.get("/gmail/callback")
def gmail_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
):
    if error:
        raise HTTPException(
            status_code=400,
            detail=f"Google OAuth failed: {error}",
        )

    if not state:
        raise HTTPException(
            status_code=400,
            detail="Missing OAuth state",
        )

    oauth_state = (
        db.query(OAuthState)
        .filter(
            OAuthState.state == state,
            OAuthState.connector_type == "gmail",
            OAuthState.used.is_(False),
        )
        .first()
    )

    if oauth_state is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid OAuth state",
        )

    try:
        expires_at = datetime.fromisoformat(oauth_state.expires_at)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid OAuth state",
        )

    if expires_at <= datetime.now(timezone.utc):
        oauth_state.used = True
        db.commit()
        raise HTTPException(
            status_code=400,
            detail="OAuth state expired",
        )

    oauth_state.used = True
    db.commit()

    if not code:
        raise HTTPException(
            status_code=400,
            detail="Missing OAuth authorization code",
        )

    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")

    if not client_id or not client_secret or not redirect_uri:
        raise HTTPException(
            status_code=500,
            detail="Google OAuth is not configured",
        )

    token_response = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri,
        },
        timeout=20,
    )

    if not token_response.ok:
        raise HTTPException(
            status_code=400,
            detail="Google token exchange failed",
        )

    tokens = token_response.json()

    if "refresh_token" not in tokens:
        raise HTTPException(
            status_code=400,
            detail="Google did not return a refresh token",
        )

    connection = (
        db.query(Connection)
        .filter(Connection.connector_type == "gmail")
        .first()
    )

    if connection is None:
        connection = Connection(
            connector_type="gmail",
            display_name="Gmail",
            status="connected",
            connection_metadata="{}",
        )
        db.add(connection)
        db.flush()
    else:
        connection.status = "connected"

    credential_data = json.dumps({
        "access_token": tokens.get("access_token"),
        "refresh_token": tokens["refresh_token"],
        "token_type": tokens.get("token_type"),
        "expires_in": tokens.get("expires_in"),
        "scope": tokens.get("scope"),
    })

    encrypted_data = encrypt_credentials(credential_data)

    credential = (
        db.query(ConnectionCredential)
        .filter(
            ConnectionCredential.connection_id == connection.id
        )
        .first()
    )

    if credential is None:
        credential = ConnectionCredential(
            connection_id=connection.id,
            encrypted_data=encrypted_data,
        )
        db.add(credential)
    else:
        credential.encrypted_data = encrypted_data

    db.commit()

    return RedirectResponse(
        "/connections?gmail=connected"
    )


@router.get("/{connection_id}")
def get_connection(
    connection_id: int,
    db: Session = Depends(get_db),
):
    connection = (
        db.query(Connection)
        .filter(Connection.id == connection_id)
        .first()
    )

    if connection is None:
        raise HTTPException(
            status_code=404,
            detail="Connection not found",
        )

    return serialize_connection(connection)


@router.delete("/{connection_id}")
def delete_connection(
    connection_id: int,
    db: Session = Depends(get_db),
):
    connection = (
        db.query(Connection)
        .filter(Connection.id == connection_id)
        .first()
    )

    if connection is None:
        raise HTTPException(
            status_code=404,
            detail="Connection not found",
        )

    db.query(ConnectionCredential).filter(
        ConnectionCredential.connection_id == connection_id
    ).delete()

    db.delete(connection)
    db.commit()

    return {"deleted": True}
