from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from lifeflow.frontend.pages import calendar


def test_get_calendar_events_success():
    """Verify successful calendar event retrieval."""

    expected_events = [
        {"id": "event-1", "summary": "Team Meeting"},
    ]

    with patch.object(
        calendar.api_client,
        "get",
        return_value={"success": True, "data": expected_events},
    ) as mock_get:
        result = calendar.get_calendar_events()

    assert result == expected_events
    mock_get.assert_called_once_with(
        "/calendar/events",
        params={},
    )


def test_get_calendar_events_with_date_range():
    """Verify calendar retrieval with date filters."""

    start = datetime(2026, 12, 26, 9, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
    end = datetime(2026, 12, 27, 18, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

    with patch.object(
        calendar.api_client,
        "get",
        return_value={"success": True, "data": []},
    ) as mock_get:
        result = calendar.get_calendar_events(start, end)

    assert result == []

    mock_get.assert_called_once_with(
        "/calendar/events",
        params={
            "start_datetime": start.isoformat(),
            "end_datetime": end.isoformat(),
        },
    )


def test_get_calendar_events_api_failure():
    """Verify unsuccessful API responses are handled."""

    with (
        patch.object(
            calendar.api_client,
            "get",
            return_value={
                "success": False,
                "message": "Calendar unavailable.",
            },
        ),
        patch.object(calendar.st, "error") as mock_error,
    ):
        result = calendar.get_calendar_events()

    assert result == []
    mock_error.assert_called_once_with("Calendar unavailable.")


def test_get_calendar_events_connection_error():
    """Verify connection exceptions are handled."""

    with (
        patch.object(
            calendar.api_client,
            "get",
            side_effect=Exception("Connection failed"),
        ),
        patch.object(calendar.st, "error") as mock_error,
    ):
        result = calendar.get_calendar_events()

    assert result == []
    assert "Connection failed" in mock_error.call_args[0][0]


def test_request_calendar_event_deletion_success():
    """Verify that deletion requests create pending confirmations."""

    event = {
        "id": "event-123",
        "summary": "Team Meeting",
    }

    api_response = {
        "success": True,
        "data": {
            "action_id": "action-123",
            "status": "pending",
        },
    }

    session_state = {}

    with (
        patch.object(
            calendar.api_client,
            "delete",
            return_value=api_response,
        ) as mock_delete,
        patch.object(calendar.st, "session_state", session_state),
        patch.object(calendar.st, "rerun") as mock_rerun,
    ):
        calendar.request_calendar_event_deletion(event)

    mock_delete.assert_called_once_with(
        "/calendar/events/event-123",
    )

    assert session_state["pending_calendar_event_deletion"] == {
        "action_id": "action-123",
        "event_id": "event-123",
        "summary": "Team Meeting",
    }

    mock_rerun.assert_called_once()


def test_request_calendar_event_deletion_failure():
    """Verify failed deletion requests are handled."""

    event = {
        "id": "event-123",
        "summary": "Team Meeting",
    }

    with (
        patch.object(
            calendar.api_client,
            "delete",
            return_value={
                "success": False,
                "message": "Unable to delete event.",
            },
        ),
        patch.object(calendar.st, "error") as mock_error,
    ):
        calendar.request_calendar_event_deletion(event)

    mock_error.assert_called_once_with("Unable to delete event.")


def test_availability_result_when_calendar_is_free():
    """Verify that an empty busy list displays a free result."""

    session_state = {
        "calendar_availability_result": {
            "busy": [],
            "errors": [],
        }
    }

    with (
        patch.object(calendar.st, "session_state", session_state),
        patch.object(calendar.st, "success") as mock_success,
    ):
        calendar.render_calendar_availability_result()

    mock_success.assert_called_once_with(
        "Your calendar is free during the selected time slot!"
    )


def test_availability_result_when_calendar_is_busy():
    """Verify that busy periods are displayed in Kolkata time."""

    from unittest.mock import MagicMock

    session_state = {
        "calendar_availability_result": {
            "busy": [
                {
                    "start": "2026-12-27T04:30:00Z",
                    "end": "2026-12-27T05:30:00Z",
                }
            ],
            "errors": [],
        }
    }

    mock_container = MagicMock()
    mock_container.__enter__.return_value = mock_container
    mock_container.__exit__.return_value = False

    with (
        patch.object(calendar.st, "session_state", session_state),
        patch.object(calendar.st, "warning") as mock_warning,
        patch.object(calendar.st, "write") as mock_write,
        patch.object(
            calendar.st,
            "container",
            return_value=mock_container,
        ),
    ):
        calendar.render_calendar_availability_result()

    mock_warning.assert_called_once_with(
        "You have existing calendar commitments during this period."
    )

    displayed_text = [str(call.args[0]) for call in mock_write.call_args_list]

    assert any("10:00 AM" in value for value in displayed_text)
    assert any("11:00 AM" in value for value in displayed_text)


def test_availability_result_with_google_errors():
    """Verify Google Calendar availability errors are displayed."""

    session_state = {
        "calendar_availability_result": {
            "busy": [],
            "errors": [{"reason": "internalError"}],
        }
    }

    with (
        patch.object(calendar.st, "session_state", session_state),
        patch.object(calendar.st, "error") as mock_error,
    ):
        calendar.render_calendar_availability_result()

    mock_error.assert_called_once_with("Google Calendar returned availability errors.")


def test_availability_result_without_previous_check():
    """Verify that no result is displayed before an availability check."""

    with (
        patch.object(calendar.st, "session_state", {}),
        patch.object(calendar.st, "success") as mock_success,
        patch.object(calendar.st, "warning") as mock_warning,
    ):
        calendar.render_calendar_availability_result()

    mock_success.assert_not_called()
    mock_warning.assert_not_called()
