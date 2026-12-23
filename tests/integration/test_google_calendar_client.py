"""Integration tests for the Google Calendar API client."""

from unittest.mock import MagicMock, patch

from lifeflow.backend.integrations.google_calendar.client import (
    get_calendar_api_client,
)


@patch("lifeflow.backend.integrations.google_calendar.client.build")
@patch("lifeflow.backend.services.calendar_service.refresh_calendar_credentials")
def test_get_calendar_api_client(
    mock_refresh_credentials,
    mock_build,
    db_session,
):
    """Test building an authenticated Google Calendar API client."""

    mock_credentials = MagicMock()
    mock_refresh_credentials.return_value = mock_credentials

    mock_calendar_client = MagicMock()
    mock_build.return_value = mock_calendar_client

    result = get_calendar_api_client(db_session)

    mock_refresh_credentials.assert_called_once_with(db_session)

    mock_build.assert_called_once_with(
        "calendar",
        "v3",
        credentials=mock_credentials,
        cache_discovery=False,
    )

    assert result is mock_calendar_client
