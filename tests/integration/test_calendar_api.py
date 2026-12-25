"""Integration tests for Google Calendar API endpoints."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from lifeflow.backend.api.v1 import calendar as calendar_api


def test_google_calendar_callback_success(client, monkeypatch):
    """Test successful Google Calendar OAuth callback."""

    # Arrange: Generate a test authorization URL and state.
    monkeypatch.setattr(
        calendar_api,
        "generate_authorization_url",
        lambda: (
            "https://example.com/authorize",
            "test-state",
            "test-code-verifier",
        ),
    )

    # Start authorization to establish the session containing OAuth state.
    authorize_response = client.get(
        "/api/v1/calendar/authorize",
        follow_redirects=False,
    )

    assert authorize_response.status_code == 307

    # Mock Google's OAuth flow and credentials.
    credentials = SimpleNamespace(token="test-access-token")

    mock_flow = MagicMock()
    mock_flow.credentials = credentials

    monkeypatch.setattr(
        calendar_api,
        "create_oauth_flow",
        lambda code_verifier=None: mock_flow,
    )

    # Mock Google account verification.
    monkeypatch.setattr(
        calendar_api,
        "get_google_account_email",
        lambda access_token: calendar_api.settings.google_calendar_email,
    )

    # Mock credential persistence.
    save_credentials_mock = MagicMock()

    monkeypatch.setattr(
        calendar_api,
        "save_calendar_credentials",
        save_credentials_mock,
    )

    # Act: Simulate Google's callback.
    response = client.get(
        "/api/v1/calendar/callback",
        params={
            "code": "test-authorization-code",
            "state": "test-state",
        },
    )

    # Assert: Verify the callback response.
    assert response.status_code == 200

    assert response.json() == {
        "message": "Google Calendar connected successfully.",
        "google_email": calendar_api.settings.google_calendar_email,
    }

    mock_flow.fetch_token.assert_called_once_with(
        code="test-authorization-code",
    )

    save_credentials_mock.assert_called_once()


def test_google_calendar_callback_missing_parameters(client):
    """Test callback rejection when authorization parameters are missing."""

    response = client.get(
        "/api/v1/calendar/callback",
        params={"code": "test-authorization-code"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == ("Missing OAuth authorization code or state.")


def test_google_calendar_callback_invalid_state(client, monkeypatch):
    """Test callback rejection when OAuth state is invalid."""

    monkeypatch.setattr(
        calendar_api,
        "generate_authorization_url",
        lambda: (
            "https://example.com/authorize",
            "expected-state",
            "test-code-verifier",
        ),
    )

    # Start authorization to store the expected state in the session.
    client.get(
        "/api/v1/calendar/authorize",
        follow_redirects=False,
    )

    response = client.get(
        "/api/v1/calendar/callback",
        params={
            "code": "test-authorization-code",
            "state": "incorrect-state",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Invalid OAuth state. Please restart authorization."
    )


def test_google_calendar_callback_authorization_error(client):
    """Test callback rejection when Google returns an authorization error."""

    response = client.get(
        "/api/v1/calendar/callback",
        params={"error": "access_denied"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == ("Google authorization failed: access_denied")


def test_google_calendar_callback_rejects_unauthorized_account(
    client,
    monkeypatch,
):
    """Test that a different Google account cannot connect to LifeFlow."""

    monkeypatch.setattr(
        calendar_api,
        "generate_authorization_url",
        lambda: (
            "https://example.com/authorize",
            "test-state",
            "test-code-verifier",
        ),
    )

    client.get(
        "/api/v1/calendar/authorize",
        follow_redirects=False,
    )

    credentials = SimpleNamespace(token="test-access-token")

    mock_flow = MagicMock()
    mock_flow.credentials = credentials

    monkeypatch.setattr(
        calendar_api,
        "create_oauth_flow",
        lambda code_verifier=None: mock_flow,
    )

    monkeypatch.setattr(
        calendar_api,
        "get_google_account_email",
        lambda access_token: "unauthorized@example.com",
    )

    save_credentials_mock = MagicMock()

    monkeypatch.setattr(
        calendar_api,
        "save_calendar_credentials",
        save_credentials_mock,
    )

    response = client.get(
        "/api/v1/calendar/callback",
        params={
            "code": "test-authorization-code",
            "state": "test-state",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "This Google account is not authorized for LifeFlow Calendar."
    )

    save_credentials_mock.assert_not_called()


def test_google_calendar_callback_missing_access_token(
    client,
    monkeypatch,
):
    """Test callback rejection when Google does not provide an access token."""

    monkeypatch.setattr(
        calendar_api,
        "generate_authorization_url",
        lambda: (
            "https://example.com/authorize",
            "test-state",
            "test-code-verifier",
        ),
    )

    client.get(
        "/api/v1/calendar/authorize",
        follow_redirects=False,
    )

    # Simulate Google returning credentials without an access token.
    credentials = SimpleNamespace(token=None)

    mock_flow = MagicMock()
    mock_flow.credentials = credentials

    monkeypatch.setattr(
        calendar_api,
        "create_oauth_flow",
        lambda code_verifier=None: mock_flow,
    )

    get_email_mock = MagicMock()

    monkeypatch.setattr(
        calendar_api,
        "get_google_account_email",
        get_email_mock,
    )

    save_credentials_mock = MagicMock()

    monkeypatch.setattr(
        calendar_api,
        "save_calendar_credentials",
        save_credentials_mock,
    )

    response = client.get(
        "/api/v1/calendar/callback",
        params={
            "code": "test-authorization-code",
            "state": "test-state",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == ("Google did not provide an access token.")

    get_email_mock.assert_not_called()
    save_credentials_mock.assert_not_called()


def test_google_calendar_callback_rejects_unverified_email(
    client,
    monkeypatch,
):
    """Test rejection when Google account email cannot be verified."""

    monkeypatch.setattr(
        calendar_api,
        "generate_authorization_url",
        lambda: (
            "https://example.com/authorize",
            "test-state",
            "test-code-verifier",
        ),
    )

    client.get(
        "/api/v1/calendar/authorize",
        follow_redirects=False,
    )

    credentials = SimpleNamespace(token="test-access-token")

    mock_flow = MagicMock()
    mock_flow.credentials = credentials

    monkeypatch.setattr(
        calendar_api,
        "create_oauth_flow",
        lambda code_verifier=None: mock_flow,
    )

    get_email_mock = MagicMock(
        side_effect=ValueError("Google account email is not verified.")
    )

    monkeypatch.setattr(
        calendar_api,
        "get_google_account_email",
        get_email_mock,
    )

    save_credentials_mock = MagicMock()

    monkeypatch.setattr(
        calendar_api,
        "save_calendar_credentials",
        save_credentials_mock,
    )

    response = client.get(
        "/api/v1/calendar/callback",
        params={
            "code": "test-authorization-code",
            "state": "test-state",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == ("Google account email could not be verified.")

    get_email_mock.assert_called_once_with("test-access-token")
    save_credentials_mock.assert_not_called()


def test_google_calendar_callback_rejects_missing_configured_email(
    client,
    monkeypatch,
):
    """Test rejection when the dedicated Google email is not configured."""

    monkeypatch.setattr(
        calendar_api.settings,
        "google_calendar_email",
        "",
    )

    monkeypatch.setattr(
        calendar_api,
        "generate_authorization_url",
        lambda: (
            "https://example.com/authorize",
            "test-state",
            "test-code-verifier",
        ),
    )

    client.get(
        "/api/v1/calendar/authorize",
        follow_redirects=False,
    )

    credentials = SimpleNamespace(token="test-access-token")

    mock_flow = MagicMock()
    mock_flow.credentials = credentials

    monkeypatch.setattr(
        calendar_api,
        "create_oauth_flow",
        lambda code_verifier=None: mock_flow,
    )

    monkeypatch.setattr(
        calendar_api,
        "get_google_account_email",
        lambda access_token: "lifeflow-test@example.com",
    )

    save_credentials_mock = MagicMock()

    monkeypatch.setattr(
        calendar_api,
        "save_calendar_credentials",
        save_credentials_mock,
    )

    response = client.get(
        "/api/v1/calendar/callback",
        params={
            "code": "test-authorization-code",
            "state": "test-state",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "This Google account is not authorized for LifeFlow Calendar."
    )

    save_credentials_mock.assert_not_called()


def test_get_calendar_events(client, monkeypatch):
    """Test retrieving upcoming Google Calendar events."""

    expected_events = [
        {
            "id": "event-123",
            "summary": "LifeFlow test meeting",
        }
    ]

    mock_list_events = MagicMock(return_value=expected_events)

    monkeypatch.setattr(
        calendar_api,
        "list_calendar_events",
        mock_list_events,
    )

    response = client.get(
        "/api/v1/calendar/events",
        params={"max_results": 10},
    )

    assert response.status_code == 200

    assert response.json() == {
        "success": True,
        "message": "Calendar events retrieved successfully.",
        "data": expected_events,
    }

    mock_list_events.assert_called_once_with(
        db=mock_list_events.call_args.kwargs["db"],
        max_results=10,
        start_datetime=None,
        end_datetime=None,
    )


def test_create_calendar_event(client, monkeypatch):
    """Test creating a Google Calendar event."""

    expected_event = {
        "id": "event-789",
        "summary": "LifeFlow API test meeting",
    }

    mock_create_event = MagicMock(return_value=expected_event)

    monkeypatch.setattr(
        calendar_api,
        "create_calendar_event",
        mock_create_event,
    )

    response = client.post(
        "/api/v1/calendar/events",
        json={
            "summary": "LifeFlow API test meeting",
            "description": "Testing event creation.",
            "start_datetime": "2026-12-26T15:00:00+05:30",
            "end_datetime": "2026-12-26T15:30:00+05:30",
            "time_zone": "Asia/Kolkata",
        },
    )

    assert response.status_code == 201

    assert response.json() == {
        "success": True,
        "message": "Calendar event created successfully.",
        "data": expected_event,
    }

    mock_create_event.assert_called_once()

    call_kwargs = mock_create_event.call_args.kwargs

    assert call_kwargs["summary"] == "LifeFlow API test meeting"
    assert call_kwargs["description"] == "Testing event creation."
    assert call_kwargs["time_zone"] == "Asia/Kolkata"


def test_update_calendar_event(client, monkeypatch):
    """Test updating an existing Google Calendar event."""

    expected_event = {
        "id": "event-789",
        "summary": "Updated LifeFlow meeting",
    }

    mock_update_event = MagicMock(return_value=expected_event)

    monkeypatch.setattr(
        calendar_api,
        "update_calendar_event",
        mock_update_event,
    )

    response = client.patch(
        "/api/v1/calendar/events/event-789",
        json={
            "summary": "Updated LifeFlow meeting",
            "description": "Updated meeting description.",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "success": True,
        "message": "Calendar event updated successfully.",
        "data": expected_event,
    }

    mock_update_event.assert_called_once()

    call_kwargs = mock_update_event.call_args.kwargs

    assert call_kwargs["event_id"] == "event-789"
    assert call_kwargs["summary"] == "Updated LifeFlow meeting"
    assert call_kwargs["description"] == "Updated meeting description."


def test_check_calendar_availability(client, monkeypatch):
    """Test checking Google Calendar availability."""

    expected_availability = {
        "time_min": "2026-12-26T14:00:00+05:30",
        "time_max": "2026-12-26T16:00:00+05:30",
        "busy": [
            {
                "start": "2026-12-26T09:30:00Z",
                "end": "2026-12-26T10:00:00Z",
            }
        ],
        "errors": [],
    }

    mock_check_availability = MagicMock(return_value=expected_availability)

    monkeypatch.setattr(
        calendar_api,
        "check_calendar_availability",
        mock_check_availability,
    )

    response = client.post(
        "/api/v1/calendar/availability",
        json={
            "start_datetime": "2026-12-26T14:00:00+05:30",
            "end_datetime": "2026-12-26T16:00:00+05:30",
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "success": True,
        "message": "Calendar availability retrieved successfully.",
        "data": expected_availability,
    }

    mock_check_availability.assert_called_once()

    call_kwargs = mock_check_availability.call_args.kwargs

    assert call_kwargs["start_datetime"].isoformat() == ("2026-12-26T14:00:00+05:30")
    assert call_kwargs["end_datetime"].isoformat() == ("2026-12-26T16:00:00+05:30")


def test_request_calendar_event_deletion(client, monkeypatch):
    """Test requesting confirmation before deleting a Calendar event."""

    expected_confirmation = SimpleNamespace(
        action_id="test-action-123",
        status="pending",
    )

    mock_create_confirmation = MagicMock(return_value=expected_confirmation)

    monkeypatch.setattr(
        calendar_api,
        "create_pending_confirmation",
        mock_create_confirmation,
    )

    response = client.delete(
        "/api/v1/calendar/events/event-123",
    )

    assert response.status_code == 200

    assert response.json() == {
        "success": True,
        "message": "Calendar event deletion requires confirmation.",
        "data": {
            "action_id": "test-action-123",
            "status": "pending",
            "event_id": "event-123",
        },
    }

    mock_create_confirmation.assert_called_once_with(
        db=mock_create_confirmation.call_args.kwargs["db"],
        action_type="delete_calendar_event",
        target_id="event-123",
        action_data={"event_id": "event-123"},
    )


def test_get_calendar_events_with_date_range(client, monkeypatch):
    """Test retrieving Google Calendar events within a date range."""

    expected_events = [
        {
            "id": "event-456",
            "summary": "Date range test meeting",
        }
    ]

    mock_list_events = MagicMock(return_value=expected_events)

    monkeypatch.setattr(
        calendar_api,
        "list_calendar_events",
        mock_list_events,
    )

    start_datetime = "2026-12-26T00:00:00+05:30"
    end_datetime = "2026-12-27T00:00:00+05:30"

    response = client.get(
        "/api/v1/calendar/events",
        params={
            "max_results": 10,
            "start_datetime": start_datetime,
            "end_datetime": end_datetime,
        },
    )

    assert response.status_code == 200

    assert response.json()["data"] == expected_events

    mock_list_events.assert_called_once_with(
        db=mock_list_events.call_args.kwargs["db"],
        max_results=10,
        start_datetime=mock_list_events.call_args.kwargs["start_datetime"],
        end_datetime=mock_list_events.call_args.kwargs["end_datetime"],
    )

    call_kwargs = mock_list_events.call_args.kwargs

    assert call_kwargs["start_datetime"].isoformat() == start_datetime
    assert call_kwargs["end_datetime"].isoformat() == end_datetime


def test_get_calendar_event(client, monkeypatch):
    """Test retrieving a single Google Calendar event."""

    expected_event = {
        "id": "event-123",
        "summary": "LifeFlow test meeting",
    }

    mock_get_event = MagicMock(return_value=expected_event)

    monkeypatch.setattr(
        calendar_api,
        "get_calendar_event",
        mock_get_event,
    )

    response = client.get(
        "/api/v1/calendar/events/event-123",
    )

    assert response.status_code == 200

    assert response.json() == {
        "success": True,
        "message": "Calendar event retrieved successfully.",
        "data": expected_event,
    }

    mock_get_event.assert_called_once_with(
        db=mock_get_event.call_args.kwargs["db"],
        event_id="event-123",
    )
