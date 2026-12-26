"""Unit tests for the LifeFlow dashboard."""

from datetime import date, datetime, timedelta
from unittest.mock import MagicMock

import pytest

from lifeflow.frontend.pages import dashboard


def test_get_task_statistics(monkeypatch):
    """Test dashboard task statistics calculation."""

    tasks = [
        {"status": "pending", "priority": "high"},
        {"status": "completed", "priority": "medium"},
        {"status": "in_progress", "priority": "high"},
        {"status": "pending", "priority": "low"},
    ]

    monkeypatch.setattr(
        dashboard.api_client,
        "get",
        MagicMock(return_value={"success": True, "data": tasks}),
    )

    result = dashboard.get_task_statistics()

    assert result == {
        "total": 4,
        "pending": 2,
        "completed": 1,
        "high_priority": 2,
    }


def test_get_task_statistics_api_failure(monkeypatch):
    """Test task statistics API failure handling."""

    monkeypatch.setattr(
        dashboard.api_client,
        "get",
        MagicMock(
            return_value={
                "success": False,
                "message": "Unable to retrieve tasks.",
            }
        ),
    )

    with pytest.raises(ValueError, match="Unable to retrieve tasks."):
        dashboard.get_task_statistics()


def test_get_upcoming_deadlines(monkeypatch):
    """Test filtering and sorting upcoming task deadlines."""

    today = date.today()

    tasks = [
        {
            "title": "Later Task",
            "status": "pending",
            "due_date": (today + timedelta(days=3)).isoformat(),
        },
        {
            "title": "Completed Task",
            "status": "completed",
            "due_date": (today + timedelta(days=1)).isoformat(),
        },
        {
            "title": "Overdue Task",
            "status": "pending",
            "due_date": (today - timedelta(days=2)).isoformat(),
        },
        {
            "title": "Today Task",
            "status": "pending",
            "due_date": today.isoformat(),
        },
        {
            "title": "No Deadline",
            "status": "pending",
            "due_date": None,
        },
    ]

    monkeypatch.setattr(
        dashboard.api_client,
        "get",
        MagicMock(return_value={"success": True, "data": tasks}),
    )

    result = dashboard.get_upcoming_deadlines()

    assert [task["title"] for task in result] == [
        "Today Task",
        "Later Task",
    ]


def test_get_upcoming_deadlines_api_failure(monkeypatch):
    """Test upcoming deadlines API failure handling."""

    monkeypatch.setattr(
        dashboard.api_client,
        "get",
        MagicMock(
            return_value={
                "success": False,
                "message": "Unable to retrieve tasks.",
            }
        ),
    )

    with pytest.raises(ValueError, match="Unable to retrieve tasks."):
        dashboard.get_upcoming_deadlines()


def test_get_recent_notes(monkeypatch):
    """Test retrieving notes ordered by most recently updated."""

    notes = [
        {
            "id": 1,
            "title": "Old Note",
            "content": "Old content",
            "updated_at": "2026-12-20T10:00:00",
        },
        {
            "id": 2,
            "title": "Latest Note",
            "content": "Latest content",
            "updated_at": "2026-12-27T10:00:00",
        },
        {
            "id": 3,
            "title": "Middle Note",
            "content": "Middle content",
            "updated_at": "2026-12-25T10:00:00",
        },
    ]

    mock_get = MagicMock(return_value={"success": True, "data": notes})

    monkeypatch.setattr(dashboard.api_client, "get", mock_get)

    result = dashboard.get_recent_notes()

    assert [note["title"] for note in result] == [
        "Latest Note",
        "Middle Note",
        "Old Note",
    ]

    mock_get.assert_called_once_with(
        "/notes",
        params={"skip": 0, "limit": 100},
    )


def test_get_recent_notes_returns_only_three(monkeypatch):
    """Test that only the three most recently updated notes are returned."""

    notes = [
        {
            "id": index,
            "title": f"Note {index}",
            "content": "Content",
            "updated_at": (datetime(2026, 12, 20) + timedelta(days=index)).isoformat(),
        }
        for index in range(5)
    ]

    monkeypatch.setattr(
        dashboard.api_client,
        "get",
        MagicMock(return_value={"success": True, "data": notes}),
    )

    result = dashboard.get_recent_notes()

    assert len(result) == 3
    assert [note["id"] for note in result] == [4, 3, 2]


def test_get_recent_notes_api_failure(monkeypatch):
    """Test recent notes API failure handling."""

    monkeypatch.setattr(
        dashboard.api_client,
        "get",
        MagicMock(
            return_value={
                "success": False,
                "message": "Unable to retrieve notes.",
            }
        ),
    )

    with pytest.raises(ValueError, match="Unable to retrieve notes."):
        dashboard.get_recent_notes()


def test_format_event_time():
    """Test formatting a timed calendar event in Indian Standard Time."""

    event = {
        "start": {
            "dateTime": "2026-12-27T01:30:00+05:30",
            "timeZone": "Asia/Kolkata",
        },
        "end": {
            "dateTime": "2026-12-27T02:30:00+05:30",
            "timeZone": "Asia/Kolkata",
        },
    }

    result = dashboard.format_event_time(event)

    assert result == "01:30 AM – 02:30 AM"


def test_format_all_day_event():
    """Test formatting an all-day calendar event."""

    event = {
        "start": {"date": "2026-12-27"},
        "end": {"date": "2026-12-28"},
    }

    result = dashboard.format_event_time(event)

    assert result == "All day"
