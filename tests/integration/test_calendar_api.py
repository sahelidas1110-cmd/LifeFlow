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
    )
