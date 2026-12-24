"""Integration tests for the LifeFlow MCP server."""

import asyncio
import json

import pytest
from mcp import Client
from sqlalchemy.orm import sessionmaker

import lifeflow.mcp_server.server as mcp_server_module
from lifeflow.backend.models.note import Note
from lifeflow.backend.models.task import Task
from lifeflow.mcp_server.server import mcp_server


@pytest.fixture
def mcp_db_session(db_session, monkeypatch):
    """Use the isolated test database for MCP tool operations."""

    test_session_factory = sessionmaker(
        bind=db_session.connection(),
        autoflush=False,
        autocommit=False,
    )

    monkeypatch.setattr(
        mcp_server_module,
        "SessionLocal",
        test_session_factory,
    )


def test_get_server_status():
    """Test the MCP server status tool."""

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool("get_server_status")

            assert result.is_error is False
            assert result.content[0].text == ("LifeFlow MCP server is running.")

    asyncio.run(run_test())


def test_get_calendar_events(mcp_db_session, monkeypatch):
    """Test retrieving calendar events through the MCP server."""

    expected_events = [
        {
            "id": "event-123",
            "summary": "LifeFlow integration test",
            "status": "confirmed",
        }
    ]

    def mock_list_calendar_events(db, max_results):
        assert max_results == 5
        return expected_events

    monkeypatch.setattr(
        mcp_server_module,
        "list_calendar_events",
        mock_list_calendar_events,
    )

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "get_calendar_events",
                arguments={"max_results": 5},
            )

            assert result.is_error is False

            events = result.structured_content["result"]

            assert len(events) == 1
            assert events[0]["id"] == "event-123"
            assert events[0]["summary"] == "LifeFlow integration test"

    asyncio.run(run_test())


def test_mcp_tool_discovery():
    """Test that all expected MCP tools are registered."""

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.list_tools()

            tool_names = {tool.name for tool in result.tools}

            expected_tools = {
                "get_server_status",
                "get_tasks",
                "create_task",
                "update_task",
                "request_task_deletion",
                "confirm_task_deletion",
                "execute_task_deletion",
                "get_notes",
                "create_note",
                "update_note",
                "search_notes",
                "request_note_deletion",
                "confirm_note_deletion",
                "execute_note_deletion",
                "get_calendar_events",
                "create_calendar_event_tool",
                "update_calendar_event_tool",
                "check_calendar_availability_tool",
                "request_calendar_event_deletion",
                "confirm_calendar_event_deletion",
                "execute_calendar_event_deletion",
            }

            assert expected_tools.issubset(tool_names)

    asyncio.run(run_test())


def test_get_tasks(mcp_db_session, db_session):
    """Test retrieving tasks through the MCP server."""

    task = Task(
        title="MCP integration test task",
        description="Testing task retrieval through MCP.",
        priority="high",
        status="pending",
    )

    db_session.add(task)
    db_session.flush()

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool("get_tasks")

            assert result.is_error is False

            tasks = result.structured_content["result"]

            assert any(
                item["id"] == task.id and item["title"] == "MCP integration test task"
                for item in tasks
            )

    asyncio.run(run_test())


def test_get_notes(mcp_db_session, db_session):
    """Test retrieving notes through the MCP server."""

    note = Note(
        title="MCP integration test note",
        content="Testing note retrieval through MCP.",
        category="Testing",
    )

    db_session.add(note)
    db_session.flush()

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool("get_notes")

            assert result.is_error is False

            notes = result.structured_content["result"]

            assert any(
                item["id"] == note.id and item["title"] == "MCP integration test note"
                for item in notes
            )

    asyncio.run(run_test())


def test_create_task(mcp_db_session, db_session):
    """Test creating a task through the MCP server."""

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "create_task",
                arguments={
                    "title": "MCP created task",
                    "description": "Testing task creation through MCP.",
                    "priority": "high",
                    "status": "pending",
                },
            )

            assert result.is_error is False

            created_task = json.loads(result.content[0].text)

            assert created_task["id"] is not None
            assert created_task["title"] == "MCP created task"
            assert created_task["priority"] == "high"
            assert created_task["status"] == "pending"

            task = db_session.get(Task, created_task["id"])

            assert task is not None
            assert task.title == "MCP created task"

    asyncio.run(run_test())


def test_create_note(mcp_db_session, db_session):
    """Test creating a note through the MCP server."""

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "create_note",
                arguments={
                    "title": "MCP created note",
                    "content": "Testing note creation through MCP.",
                    "category": "Testing",
                },
            )

            assert result.is_error is False

            created_note = result.structured_content

            assert created_note["id"] is not None
            assert created_note["title"] == "MCP created note"
            assert created_note["content"] == ("Testing note creation through MCP.")
            assert created_note["category"] == "Testing"

            note = db_session.get(Note, created_note["id"])

            assert note is not None
            assert note.title == "MCP created note"

    asyncio.run(run_test())


def test_update_task(mcp_db_session, db_session):
    """Test updating a task through the MCP server."""

    task = Task(
        title="Original task title",
        priority="medium",
        status="pending",
    )
    db_session.add(task)
    db_session.flush()

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "update_task",
                arguments={
                    "task_id": task.id,
                    "title": "Updated task title",
                    "priority": "high",
                },
            )

            assert result.is_error is False

            updated_task = json.loads(result.content[0].text)

            assert updated_task["id"] == task.id
            assert updated_task["title"] == "Updated task title"
            assert updated_task["priority"] == "high"
            assert updated_task["status"] == "pending"

            db_session.refresh(task)

            assert task.title == "Updated task title"
            assert task.priority == "high"

    asyncio.run(run_test())


def test_update_note(mcp_db_session, db_session):
    """Test updating a note through the MCP server."""

    note = Note(
        title="Original note title",
        content="Original note content.",
        category="Testing",
    )
    db_session.add(note)
    db_session.flush()

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "update_note",
                arguments={
                    "note_id": note.id,
                    "title": "Updated note title",
                    "category": "Development",
                },
            )

            assert result.is_error is False

            updated_note = result.structured_content

            assert updated_note["id"] == note.id
            assert updated_note["title"] == "Updated note title"
            assert updated_note["content"] == "Original note content."
            assert updated_note["category"] == "Development"

            db_session.refresh(note)

            assert note.title == "Updated note title"
            assert note.category == "Development"

    asyncio.run(run_test())


def test_search_notes(mcp_db_session, db_session):
    """Test searching notes through the MCP server."""

    note = Note(
        title="Python learning notes",
        content="Important concepts about Python and FastAPI.",
        category="Development",
    )
    db_session.add(note)
    db_session.flush()

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "search_notes",
                arguments={
                    "query": "Python",
                },
            )

            assert result.is_error is False

            notes = result.structured_content["result"]

            assert any(
                item["id"] == note.id and item["title"] == "Python learning notes"
                for item in notes
            )

    asyncio.run(run_test())


def test_note_deletion_workflow(mcp_db_session, db_session):
    """Test note deletion through the complete MCP confirmation workflow."""

    note = Note(
        title="Note for MCP deletion",
        content="This note will be deleted through MCP.",
        category="Testing",
    )
    db_session.add(note)
    db_session.flush()
    note_id = note.id

    async def run_test():
        async with Client(mcp_server) as client:
            request_result = await client.call_tool(
                "request_note_deletion",
                arguments={"note_id": note.id},
            )

            assert request_result.is_error is False

            action_id = request_result.structured_content["action_id"]
            assert request_result.structured_content["status"] == "pending"

            approval_result = await client.call_tool(
                "confirm_note_deletion",
                arguments={
                    "action_id": action_id,
                    "decision": "approved",
                },
            )

            assert approval_result.is_error is False
            assert approval_result.structured_content["status"] == "approved"

            execution_result = await client.call_tool(
                "execute_note_deletion",
                arguments={"action_id": action_id},
            )

            assert execution_result.is_error is False
            assert execution_result.structured_content["status"] == "executed"

            db_session.expire_all()
            assert db_session.get(Note, note_id) is None

    asyncio.run(run_test())


def test_task_deletion_workflow(mcp_db_session, db_session):
    """Test task deletion through the complete MCP confirmation workflow."""

    task = Task(
        title="Task for MCP deletion",
        description="This task will be deleted through MCP.",
        priority="medium",
        status="pending",
    )
    db_session.add(task)
    db_session.flush()
    task_id = task.id

    async def run_test():
        async with Client(mcp_server) as client:
            request_result = await client.call_tool(
                "request_task_deletion",
                arguments={"task_id": task.id},
            )

            assert request_result.is_error is False

            action_id = request_result.structured_content["action_id"]
            assert request_result.structured_content["status"] == "pending"

            approval_result = await client.call_tool(
                "confirm_task_deletion",
                arguments={
                    "action_id": action_id,
                    "decision": "approved",
                },
            )

            assert approval_result.is_error is False
            assert approval_result.structured_content["status"] == "approved"

            execution_result = await client.call_tool(
                "execute_task_deletion",
                arguments={"action_id": action_id},
            )

            assert execution_result.is_error is False
            assert execution_result.structured_content["status"] == "executed"

            db_session.expire_all()
            assert db_session.get(Task, task_id) is None

    asyncio.run(run_test())


def test_create_calendar_event_tool(mcp_db_session, monkeypatch):
    """Test creating a calendar event through the MCP server."""

    expected_event = {
        "id": "created-event-123",
        "summary": "MCP created event",
        "status": "confirmed",
    }

    def mock_create_calendar_event(
        db,
        summary,
        start_datetime,
        end_datetime,
        time_zone,
        description=None,
    ):
        assert summary == "MCP created event"
        assert time_zone == "Asia/Kolkata"
        return expected_event

    monkeypatch.setattr(
        mcp_server_module,
        "create_calendar_event",
        mock_create_calendar_event,
    )

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "create_calendar_event_tool",
                arguments={
                    "summary": "MCP created event",
                    "start_datetime": "2026-12-25T10:00:00+05:30",
                    "end_datetime": "2026-12-25T11:00:00+05:30",
                    "time_zone": "Asia/Kolkata",
                    "description": "Testing event creation through MCP.",
                },
            )

            assert result.is_error is False
            event = result.structured_content

            assert event["id"] == "created-event-123"
            assert event["summary"] == "MCP created event"
            assert event["status"] == "confirmed"

    asyncio.run(run_test())


def test_update_calendar_event_tool(mcp_db_session, monkeypatch):
    """Test updating a calendar event through the MCP server."""

    expected_event = {
        "id": "event-123",
        "summary": "Updated MCP event",
        "status": "confirmed",
    }

    def mock_update_calendar_event(
        db,
        event_id,
        summary=None,
        description=None,
        start_datetime=None,
        end_datetime=None,
        time_zone=None,
    ):
        assert event_id == "event-123"
        assert summary == "Updated MCP event"
        return expected_event

    monkeypatch.setattr(
        mcp_server_module,
        "update_calendar_event",
        mock_update_calendar_event,
    )

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "update_calendar_event_tool",
                arguments={
                    "event_id": "event-123",
                    "summary": "Updated MCP event",
                },
            )

            assert result.is_error is False
            event = result.structured_content

            assert event["id"] == "event-123"
            assert event["summary"] == "Updated MCP event"

    asyncio.run(run_test())


def test_check_calendar_availability_tool(mcp_db_session, monkeypatch):
    """Test checking calendar availability through the MCP server."""

    expected_availability = {
        "time_min": "2026-12-25T10:00:00+05:30",
        "time_max": "2026-12-25T11:00:00+05:30",
        "busy": [],
        "errors": [],
    }

    def mock_check_calendar_availability(
        db,
        start_datetime,
        end_datetime,
    ):
        return expected_availability

    monkeypatch.setattr(
        mcp_server_module,
        "check_calendar_availability",
        mock_check_calendar_availability,
    )

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.call_tool(
                "check_calendar_availability_tool",
                arguments={
                    "start_datetime": "2026-12-25T10:00:00+05:30",
                    "end_datetime": "2026-12-25T11:00:00+05:30",
                },
            )

            assert result.is_error is False
            availability = result.structured_content

            assert availability["busy"] == []
            assert availability["errors"] == []

    asyncio.run(run_test())


def test_calendar_event_deletion_workflow(mcp_db_session, monkeypatch):
    """Test calendar event deletion through the MCP confirmation workflow."""

    event_id = "event-to-delete-123"
    deleted_events = []

    def mock_delete_calendar_event(db, event_id):
        deleted_events.append(event_id)
        return {
            "event_id": event_id,
            "status": "deleted",
            "message": "Calendar event deleted successfully.",
        }

    import lifeflow.backend.services.confirmation_service as confirmation_module

    monkeypatch.setattr(
        confirmation_module,
        "delete_calendar_event",
        mock_delete_calendar_event,
    )

    async def run_test():
        async with Client(mcp_server) as client:
            request_result = await client.call_tool(
                "request_calendar_event_deletion",
                arguments={"event_id": event_id},
            )

            assert request_result.is_error is False

            action_id = request_result.structured_content["action_id"]
            assert request_result.structured_content["status"] == "pending"

            approval_result = await client.call_tool(
                "confirm_calendar_event_deletion",
                arguments={
                    "action_id": action_id,
                    "decision": "approved",
                },
            )

            assert approval_result.is_error is False
            assert approval_result.structured_content["status"] == "approved"

            execution_result = await client.call_tool(
                "execute_calendar_event_deletion",
                arguments={"action_id": action_id},
            )

            assert execution_result.is_error is False
            assert execution_result.structured_content["status"] == "executed"

            assert deleted_events == [event_id]

    asyncio.run(run_test())


def test_resource_discovery():
    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.list_resources()

            resource_uris = {str(resource.uri) for resource in result.resources}

            assert "lifeflow://tasks" in resource_uris
            assert "lifeflow://notes" in resource_uris
            assert "lifeflow://calendar/events" in resource_uris

    asyncio.run(run_test())


def test_task_resource(mcp_db_session):
    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.read_resource("lifeflow://tasks")

            assert result.contents
            assert result.contents[0].text is not None

    asyncio.run(run_test())


def test_note_resource(mcp_db_session):
    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.read_resource("lifeflow://notes")

            assert result.contents
            assert result.contents[0].text is not None

    asyncio.run(run_test())


def test_calendar_resource(mcp_db_session, monkeypatch):
    monkeypatch.setattr(
        "lifeflow.mcp_server.server.list_calendar_events",
        lambda db, max_results=20: [],
    )

    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.read_resource("lifeflow://calendar/events")

            assert result.contents
            assert result.contents[0].text is not None

    asyncio.run(run_test())


def test_prompt_discovery():
    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.list_prompts()

            prompt_names = {prompt.name for prompt in result.prompts}

            assert "daily_planning" in prompt_names
            assert "prioritize_tasks" in prompt_names
            assert "meeting_preparation" in prompt_names

    asyncio.run(run_test())


def test_daily_planning_prompt():
    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.get_prompt(
                "daily_planning",
                arguments={
                    "planning_date": "2026-12-24",
                    "focus": "interview preparation",
                },
            )

            assert result.messages
            assert "2026-12-24" in result.messages[0].content.text
            assert "interview preparation" in result.messages[0].content.text

    asyncio.run(run_test())


def test_prioritize_tasks_prompt_default_argument():
    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.get_prompt("prioritize_tasks")

            assert result.messages
            assert "complete the most important work" in result.messages[0].content.text

    asyncio.run(run_test())


def test_meeting_preparation_prompt():
    async def run_test():
        async with Client(mcp_server) as client:
            result = await client.get_prompt(
                "meeting_preparation",
                arguments={
                    "meeting_title": "Project Review",
                    "preparation_goal": "review project milestones",
                },
            )

            assert result.messages
            prompt_text = result.messages[0].content.text

            assert "Project Review" in prompt_text
            assert "review project milestones" in prompt_text

    asyncio.run(run_test())
