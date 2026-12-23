"""Business logic for Google Calendar integration."""

from datetime import datetime, timezone

from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials
from sqlalchemy.orm import Session

from lifeflow.backend.core.config import settings
from lifeflow.backend.integrations.google_calendar.client import (
    get_calendar_api_client,
)
from lifeflow.backend.integrations.google_calendar.token_encryption import (
    decrypt_token,
    encrypt_token,
)
from lifeflow.backend.models.calendar_connection import CalendarConnection
from lifeflow.backend.repositories.calendar_connection_repository import (
    create_calendar_connection,
    get_calendar_connection,
    update_calendar_connection,
)


def save_calendar_credentials(
    db: Session,
    google_email: str,
    credentials: Credentials,
) -> CalendarConnection:
    """Save Google Calendar credentials with encrypted tokens."""

    if not credentials.token:
        raise ValueError("Google did not provide an access token.")

    existing_connection = get_calendar_connection(db)

    refresh_token = credentials.refresh_token

    if not refresh_token and not existing_connection:
        raise ValueError("Google did not provide a refresh token.")

    connection_data = {
        "google_email": google_email,
        "access_token": encrypt_token(credentials.token),
        "token_expiry": credentials.expiry,
        "scopes": " ".join(credentials.scopes or []),
    }

    if refresh_token:
        connection_data["refresh_token"] = encrypt_token(refresh_token)

    if existing_connection:
        return update_calendar_connection(
            db,
            existing_connection,
            connection_data,
        )

    return create_calendar_connection(db, connection_data)


def get_calendar_credentials(
    db: Session,
) -> Credentials | None:
    """Retrieve and decrypt stored Google Calendar credentials."""

    connection = get_calendar_connection(db)

    if not connection:
        return None

    expiry = connection.token_expiry

    if expiry and expiry.tzinfo is not None:
        expiry = expiry.astimezone(timezone.utc).replace(tzinfo=None)

    return Credentials(
        token=decrypt_token(connection.access_token),
        refresh_token=(
            decrypt_token(connection.refresh_token)
            if connection.refresh_token
            else None
        ),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=connection.scopes.split() if connection.scopes else None,
        expiry=expiry,
    )


def refresh_calendar_credentials(
    db: Session,
) -> Credentials:
    """Refresh expired Google Calendar credentials."""

    credentials = get_calendar_credentials(db)

    if not credentials:
        raise ValueError("Google Calendar is not connected.")

    if credentials.expired:
        if not credentials.refresh_token:
            raise ValueError("Google refresh token is unavailable.")

        credentials.refresh(GoogleAuthRequest())

        if not credentials.token:
            raise ValueError("Google did not return a refreshed access token.")

        connection = get_calendar_connection(db)

        if connection:
            connection_data = {
                "access_token": encrypt_token(credentials.token),
                "token_expiry": credentials.expiry,
            }

            if credentials.refresh_token:
                connection_data["refresh_token"] = encrypt_token(
                    credentials.refresh_token
                )

            update_calendar_connection(
                db,
                connection,
                connection_data,
            )

    return credentials


def list_calendar_events(
    db: Session,
    max_results: int = 20,
) -> list[dict]:
    """Retrieve upcoming events from the primary Google Calendar."""

    service = get_calendar_api_client(db)

    events_result = (
        service.events()
        .list(
            calendarId="primary",
            maxResults=max_results,
            timeMin=datetime.now(timezone.utc).isoformat(),
            singleEvents=True,
            orderBy="startTime",
        )
        .execute()
    )

    return events_result.get("items", [])
