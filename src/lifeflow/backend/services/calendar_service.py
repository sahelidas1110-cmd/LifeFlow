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
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
) -> list[dict]:
    """Retrieve calendar events within an optional date range."""

    if start_datetime is not None and start_datetime.tzinfo is None:
        raise ValueError("Start datetime must include timezone information.")

    if end_datetime is not None and end_datetime.tzinfo is None:
        raise ValueError("End datetime must include timezone information.")

    effective_start = start_datetime or datetime.now(timezone.utc)

    if end_datetime is not None and end_datetime <= effective_start:
        raise ValueError("End time must be after start time.")

    service = get_calendar_api_client(db)

    query_parameters = {
        "calendarId": "primary",
        "maxResults": max_results,
        "timeMin": effective_start.isoformat(),
        "singleEvents": True,
        "orderBy": "startTime",
    }

    if end_datetime is not None:
        query_parameters["timeMax"] = end_datetime.isoformat()

    events_result = service.events().list(**query_parameters).execute()

    return events_result.get("items", [])


def get_calendar_event(
    db: Session,
    event_id: str,
) -> dict:
    """Retrieve a single event from the primary Google Calendar."""

    service = get_calendar_api_client(db)

    event = (
        service.events()
        .get(
            calendarId="primary",
            eventId=event_id,
        )
        .execute()
    )

    return event


def create_calendar_event(
    db: Session,
    summary: str,
    start_datetime: datetime,
    end_datetime: datetime,
    time_zone: str,
    description: str | None = None,
) -> dict:
    """Create an event in the primary Google Calendar."""

    if start_datetime.tzinfo is None or end_datetime.tzinfo is None:
        raise ValueError("Event datetimes must include timezone information.")

    if end_datetime <= start_datetime:
        raise ValueError("Event end time must be after its start time.")

    event = {
        "summary": summary,
        "start": {
            "dateTime": start_datetime.isoformat(),
            "timeZone": time_zone,
        },
        "end": {
            "dateTime": end_datetime.isoformat(),
            "timeZone": time_zone,
        },
    }

    if description:
        event["description"] = description

    service = get_calendar_api_client(db)

    created_event = (
        service.events()
        .insert(
            calendarId="primary",
            body=event,
        )
        .execute()
    )

    return created_event


def update_calendar_event(
    db: Session,
    event_id: str,
    summary: str | None = None,
    description: str | None = None,
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
    time_zone: str | None = None,
) -> dict:
    """Update an existing event in the primary Google Calendar."""

    service = get_calendar_api_client(db)

    existing_event = (
        service.events()
        .get(
            calendarId="primary",
            eventId=event_id,
        )
        .execute()
    )

    if summary is not None:
        existing_event["summary"] = summary

    if description is not None:
        existing_event["description"] = description

    if start_datetime is not None or end_datetime is not None or time_zone is not None:
        current_start = existing_event.get("start", {})
        current_end = existing_event.get("end", {})

        start = start_datetime or datetime.fromisoformat(current_start["dateTime"])
        end = end_datetime or datetime.fromisoformat(current_end["dateTime"])

        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("Event datetimes must include timezone information.")

        if end <= start:
            raise ValueError("Event end time must be after its start time.")

        event_time_zone = time_zone or current_start.get(
            "timeZone",
            "UTC",
        )

        existing_event["start"] = {
            "dateTime": start.isoformat(),
            "timeZone": event_time_zone,
        }

        existing_event["end"] = {
            "dateTime": end.isoformat(),
            "timeZone": event_time_zone,
        }

    return (
        service.events()
        .update(
            calendarId="primary",
            eventId=event_id,
            body=existing_event,
        )
        .execute()
    )


def delete_calendar_event(
    db: Session,
    event_id: str,
) -> dict:
    """Delete an event from the primary Google Calendar."""

    service = get_calendar_api_client(db)

    service.events().delete(
        calendarId="primary",
        eventId=event_id,
    ).execute()

    return {
        "event_id": event_id,
        "status": "deleted",
        "message": "Calendar event deleted successfully.",
    }


def check_calendar_availability(
    db: Session,
    start_datetime: datetime,
    end_datetime: datetime,
) -> dict:
    """Retrieve busy periods from the primary Google Calendar."""

    if start_datetime.tzinfo is None or end_datetime.tzinfo is None:
        raise ValueError("Datetimes must include timezone information.")

    if end_datetime <= start_datetime:
        raise ValueError("End time must be after start time.")

    service = get_calendar_api_client(db)

    result = (
        service.freebusy()
        .query(
            body={
                "timeMin": start_datetime.isoformat(),
                "timeMax": end_datetime.isoformat(),
                "items": [{"id": "primary"}],
            }
        )
        .execute()
    )

    calendar_data = result.get("calendars", {}).get("primary", {})

    return {
        "time_min": start_datetime.isoformat(),
        "time_max": end_datetime.isoformat(),
        "busy": calendar_data.get("busy", []),
        "errors": calendar_data.get("errors", []),
    }
