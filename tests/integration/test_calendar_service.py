"""Integration tests for Google Calendar services."""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from google.oauth2.credentials import Credentials

from lifeflow.backend.services.calendar_service import (
    get_calendar_credentials,
    refresh_calendar_credentials,
    save_calendar_credentials,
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
