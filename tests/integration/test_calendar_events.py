"""Integration tests for Google Calendar event operations."""

from unittest.mock import MagicMock, patch

from lifeflow.backend.services.calendar_service import list_calendar_events


@patch("lifeflow.backend.services.calendar_service.get_calendar_api_client")
def test_list_calendar_events(mock_get_client, db_session):
    """Test retrieving upcoming Google Calendar events."""

    mock_service = MagicMock()
    mock_get_client.return_value = mock_service

    expected_events = [
        {
            "id": "event-123",
            "summary": "LifeFlow test meeting",
        }
    ]

    mock_service.events.return_value.list.return_value.execute.return_value = {
        "items": expected_events
    }

    result = list_calendar_events(db_session, max_results=10)

    mock_get_client.assert_called_once_with(db_session)

    mock_service.events.return_value.list.assert_called_once()

    query_params = mock_service.events.return_value.list.call_args.kwargs

    assert query_params["calendarId"] == "primary"
    assert query_params["maxResults"] == 10
    assert query_params["singleEvents"] is True
    assert query_params["orderBy"] == "startTime"
    assert "timeMin" in query_params

    assert result == expected_events
