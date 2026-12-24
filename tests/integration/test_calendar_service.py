"""Integration tests for Google Calendar services."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from google.oauth2.credentials import Credentials

from lifeflow.backend.services.calendar_service import (
    check_calendar_availability,
    create_calendar_event,
    delete_calendar_event,
    get_calendar_credentials,
    refresh_calendar_credentials,
    save_calendar_credentials,
    update_calendar_event,
)


def test_save_and_retrieve_calendar_credentials(db_session):
    """Test encrypted credential persistence and retrieval."""

    original_credentials = Credentials(
        token="test-access-token",
        refresh_token="test-refresh-token",
        token_uri="https://oauth2.googleapis.com/token",
        client_id="test-client-id",
        client_secret="test-client-secret",
        scopes=[
            "https://www.googleapis.com/auth/calendar",
            "openid",
        ],
    )

    saved_connection = save_calendar_credentials(
        db=db_session,
        google_email="lifeflow-test@example.com",
        credentials=original_credentials,
    )

    assert saved_connection.google_email == "lifeflow-test@example.com"
    assert saved_connection.access_token != "test-access-token"
    assert saved_connection.refresh_token != "test-refresh-token"

    retrieved_credentials = get_calendar_credentials(db_session)

    assert retrieved_credentials is not None
    assert retrieved_credentials.token == "test-access-token"
    assert retrieved_credentials.refresh_token == "test-refresh-token"
    assert "openid" in retrieved_credentials.scopes


def test_update_existing_calendar_connection(db_session):
    """Test updating an existing Google Calendar connection."""

    first_credentials = Credentials(
        token="first-access-token",
        refresh_token="first-refresh-token",
        token_uri="https://oauth2.googleapis.com/token",
        client_id="test-client-id",
        client_secret="test-client-secret",
        scopes=["https://www.googleapis.com/auth/calendar"],
    )

    first_connection = save_calendar_credentials(
        db=db_session,
        google_email="lifeflow-test@example.com",
        credentials=first_credentials,
    )

    second_credentials = Credentials(
        token="second-access-token",
        refresh_token="second-refresh-token",
        token_uri="https://oauth2.googleapis.com/token",
        client_id="test-client-id",
        client_secret="test-client-secret",
        scopes=["https://www.googleapis.com/auth/calendar"],
    )

    updated_connection = save_calendar_credentials(
        db=db_session,
        google_email="lifeflow-test@example.com",
        credentials=second_credentials,
    )

    assert updated_connection.id == first_connection.id

    retrieved_credentials = get_calendar_credentials(db_session)

    assert retrieved_credentials is not None
    assert retrieved_credentials.token == "second-access-token"
    assert retrieved_credentials.refresh_token == "second-refresh-token"


def test_preserve_existing_refresh_token(db_session):
    """Test that a missing refresh token does not overwrite the existing one."""

    first_credentials = Credentials(
        token="first-access-token",
        refresh_token="original-refresh-token",
        token_uri="https://oauth2.googleapis.com/token",
        client_id="test-client-id",
        client_secret="test-client-secret",
        scopes=["https://www.googleapis.com/auth/calendar"],
    )

    save_calendar_credentials(
        db=db_session,
        google_email="lifeflow-test@example.com",
        credentials=first_credentials,
    )

    second_credentials = Credentials(
        token="second-access-token",
        refresh_token=None,
        token_uri="https://oauth2.googleapis.com/token",
        client_id="test-client-id",
        client_secret="test-client-secret",
        scopes=["https://www.googleapis.com/auth/calendar"],
    )

    save_calendar_credentials(
        db=db_session,
        google_email="lifeflow-test@example.com",
        credentials=second_credentials,
    )

    retrieved_credentials = get_calendar_credentials(db_session)

    assert retrieved_credentials is not None
    assert retrieved_credentials.token == "second-access-token"
    assert retrieved_credentials.refresh_token == "original-refresh-token"


def test_refresh_expired_calendar_credentials(db_session):
    """Test refreshing expired credentials and persisting the new token."""

    expired_credentials = Credentials(
        token="expired-access-token",
        refresh_token="existing-refresh-token",
        token_uri="https://oauth2.googleapis.com/token",
        client_id="test-client-id",
        client_secret="test-client-secret",
        scopes=["https://www.googleapis.com/auth/calendar"],
        expiry=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1),
    )

    save_calendar_credentials(
        db=db_session,
        google_email="lifeflow-test@example.com",
        credentials=expired_credentials,
    )

    with patch.object(
        Credentials,
        "refresh",
        autospec=True,
    ) as mock_refresh:

        def simulate_refresh(credentials, request):
            credentials.token = "refreshed-access-token"
            credentials.expiry = datetime.now(timezone.utc).replace(
                tzinfo=None
            ) + timedelta(hours=1)

        mock_refresh.side_effect = simulate_refresh

        refreshed_credentials = refresh_calendar_credentials(db_session)

    assert mock_refresh.called
    assert refreshed_credentials.token == "refreshed-access-token"

    retrieved_credentials = get_calendar_credentials(db_session)

    assert retrieved_credentials is not None
    assert retrieved_credentials.token == "refreshed-access-token"
    assert retrieved_credentials.refresh_token == "existing-refresh-token"


def create_mock_calendar_client():
    """Create a mock Google Calendar API client."""

    from unittest.mock import MagicMock

    mock_client = MagicMock()
    return mock_client


def test_create_calendar_event(db_session, monkeypatch):
    """Test creating a Google Calendar event."""

    mock_client = create_mock_calendar_client()

    expected_event = {
        "id": "created-event-123",
        "summary": "LifeFlow test event",
        "status": "confirmed",
    }

    mock_client.events.return_value.insert.return_value.execute.return_value = (
        expected_event
    )

    monkeypatch.setattr(
        "lifeflow.backend.services.calendar_service.get_calendar_api_client",
        lambda db: mock_client,
    )

    start_datetime = datetime(
        2026, 12, 25, 10, 0, tzinfo=timezone(timedelta(hours=5, minutes=30))
    )
    end_datetime = datetime(
        2026, 12, 25, 11, 0, tzinfo=timezone(timedelta(hours=5, minutes=30))
    )

    result = create_calendar_event(
        db=db_session,
        summary="LifeFlow test event",
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        time_zone="Asia/Kolkata",
        description="Testing calendar event creation.",
    )

    assert result == expected_event

    mock_client.events.return_value.insert.assert_called_once()

    insert_arguments = mock_client.events.return_value.insert.call_args.kwargs

    assert insert_arguments["calendarId"] == "primary"
    assert insert_arguments["body"]["summary"] == "LifeFlow test event"
    assert insert_arguments["body"]["description"] == (
        "Testing calendar event creation."
    )


def test_update_calendar_event(db_session, monkeypatch):
    """Test updating an existing Google Calendar event."""

    mock_client = create_mock_calendar_client()

    existing_event = {
        "id": "event-123",
        "summary": "Original event",
        "start": {
            "dateTime": "2026-12-25T10:00:00+05:30",
            "timeZone": "Asia/Kolkata",
        },
        "end": {
            "dateTime": "2026-12-25T11:00:00+05:30",
            "timeZone": "Asia/Kolkata",
        },
    }

    updated_event = {
        **existing_event,
        "summary": "Updated LifeFlow event",
    }

    mock_client.events.return_value.get.return_value.execute.return_value = (
        existing_event.copy()
    )
    mock_client.events.return_value.update.return_value.execute.return_value = (
        updated_event
    )

    monkeypatch.setattr(
        "lifeflow.backend.services.calendar_service.get_calendar_api_client",
        lambda db: mock_client,
    )

    result = update_calendar_event(
        db=db_session,
        event_id="event-123",
        summary="Updated LifeFlow event",
    )

    assert result == updated_event

    mock_client.events.return_value.get.assert_called_once_with(
        calendarId="primary",
        eventId="event-123",
    )

    mock_client.events.return_value.update.assert_called_once()

    update_arguments = mock_client.events.return_value.update.call_args.kwargs

    assert update_arguments["calendarId"] == "primary"
    assert update_arguments["eventId"] == "event-123"
    assert update_arguments["body"]["summary"] == "Updated LifeFlow event"


def test_delete_calendar_event(db_session, monkeypatch):
    """Test deleting a Google Calendar event."""

    mock_client = create_mock_calendar_client()

    mock_client.events.return_value.delete.return_value.execute.return_value = None

    monkeypatch.setattr(
        "lifeflow.backend.services.calendar_service.get_calendar_api_client",
        lambda db: mock_client,
    )

    result = delete_calendar_event(
        db=db_session,
        event_id="event-to-delete-123",
    )

    assert result["event_id"] == "event-to-delete-123"
    assert result["status"] == "deleted"

    mock_client.events.return_value.delete.assert_called_once_with(
        calendarId="primary",
        eventId="event-to-delete-123",
    )


def test_check_calendar_availability(db_session, monkeypatch):
    """Test checking Google Calendar availability."""

    mock_client = create_mock_calendar_client()

    expected_response = {
        "calendars": {
            "primary": {
                "busy": [],
            }
        }
    }

    mock_client.freebusy.return_value.query.return_value.execute.return_value = (
        expected_response
    )

    monkeypatch.setattr(
        "lifeflow.backend.services.calendar_service.get_calendar_api_client",
        lambda db: mock_client,
    )

    start_datetime = datetime(
        2026, 12, 25, 10, 0, tzinfo=timezone(timedelta(hours=5, minutes=30))
    )
    end_datetime = datetime(
        2026, 12, 25, 11, 0, tzinfo=timezone(timedelta(hours=5, minutes=30))
    )

    result = check_calendar_availability(
        db=db_session,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
    )

    assert result["busy"] == []
    assert result["errors"] == []

    mock_client.freebusy.return_value.query.assert_called_once()

    query_arguments = mock_client.freebusy.return_value.query.call_args.kwargs

    assert query_arguments["body"]["items"] == [{"id": "primary"}]
