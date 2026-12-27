"""LifeFlow MCP server initialization."""

import os
import asyncio
import json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from mcp.server import MCPServer

from lifeflow.backend.core.config import settings
from lifeflow.backend.database.session import SessionLocal
from lifeflow.backend.schemas.note import (
    NoteCreate,
    NoteResponse,
    NoteUpdate,
)
from lifeflow.backend.schemas.task import (
    TaskCreate,
    TaskResponse,
    TaskUpdate,
)
from lifeflow.backend.services.calendar_service import (
    check_calendar_availability,
    create_calendar_event,
    list_calendar_events,
    update_calendar_event,
)
from lifeflow.backend.services.confirmation_service import (
    create_pending_confirmation,
    execute_confirmed_calendar_event_deletion,
    execute_confirmed_note_deletion,
    execute_confirmed_task_deletion,
    process_confirmation,
)
from lifeflow.backend.services.note_service import (
    create_note_service,
    get_all_notes_service,
    get_note_service,
    search_notes_service,
    update_note_service,
)
from lifeflow.backend.services.task_service import (
    create_task_service,
    get_all_tasks_service,
    get_task_service,
    update_task_service,
)

mcp_server = MCPServer(
    "LifeFlow",
)


@mcp_server.tool()
def get_server_status() -> str:
    """Check whether the LifeFlow MCP server is operational."""

    return "LifeFlow MCP server is running."


@mcp_server.tool()
def get_calendar_events(max_results: int = 20) -> list[dict[str, Any]]:
    """Retrieve upcoming events from the connected Google Calendar."""

    if not 1 <= max_results <= 100:
        raise ValueError("max_results must be between 1 and 100.")

    with SessionLocal() as db:
        return list_calendar_events(
            db=db,
            max_results=max_results,
        )


@mcp_server.tool()
def create_calendar_event_tool(
    summary: str,
    start_datetime: datetime,
    end_datetime: datetime,
    time_zone: str,
    description: str | None = None,
) -> dict[str, Any]:
    """Create an event in the connected Google Calendar."""

    timezone = ZoneInfo(settings.app_timezone)

    if start_datetime.tzinfo is None:
        start_datetime = start_datetime.replace(tzinfo=timezone)

    if end_datetime.tzinfo is None:
        end_datetime = end_datetime.replace(tzinfo=timezone)

    with SessionLocal() as db:
        return create_calendar_event(
            db=db,
            summary=summary,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            time_zone=time_zone,
            description=description,
        )


@mcp_server.tool()
def update_calendar_event_tool(
    event_id: str,
    summary: str | None = None,
    description: str | None = None,
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
    time_zone: str | None = None,
) -> dict[str, Any]:
    """Update an existing event in the connected Google Calendar."""

    with SessionLocal() as db:
        return update_calendar_event(
            db=db,
            event_id=event_id,
            summary=summary,
            description=description,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            time_zone=time_zone,
        )


@mcp_server.tool()
def check_calendar_availability_tool(
    start_datetime: datetime,
    end_datetime: datetime,
) -> dict[str, Any]:
    """Check busy periods in the connected Google Calendar."""

    timezone = ZoneInfo(settings.app_timezone)

    if start_datetime.tzinfo is None:
        start_datetime = start_datetime.replace(tzinfo=timezone)

    if end_datetime.tzinfo is None:
        end_datetime = end_datetime.replace(tzinfo=timezone)

    with SessionLocal() as db:
        return check_calendar_availability(
            db=db,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
        )


@mcp_server.tool()
def request_calendar_event_deletion(event_id: str) -> dict[str, str]:
    """Request confirmation before deleting a Google Calendar event."""

    with SessionLocal() as db:
        confirmation = create_pending_confirmation(
            db=db,
            action_type="delete_calendar_event",
            target_id=event_id,
            action_data={"event_id": event_id},
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": "Calendar event deletion requires confirmation.",
        }


@mcp_server.tool()
def confirm_calendar_event_deletion(
    action_id: str,
    decision: str,
) -> dict[str, str]:
    """Approve or reject a pending Calendar event deletion."""

    with SessionLocal() as db:
        confirmation = process_confirmation(
            db=db,
            action_id=action_id,
            decision=decision,
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": f"Calendar event deletion {confirmation.status}.",
        }


@mcp_server.tool()
def execute_calendar_event_deletion(
    action_id: str,
) -> dict[str, str]:
    """Execute an approved Calendar event deletion."""

    with SessionLocal() as db:
        confirmation = execute_confirmed_calendar_event_deletion(
            db=db,
            action_id=action_id,
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": "Calendar event deletion executed successfully.",
        }


@mcp_server.tool()
def get_tasks() -> list[dict[str, Any]]:
    """Retrieve all tasks from the LifeFlow database."""

    with SessionLocal() as db:
        tasks = get_all_tasks_service(db)

        return [
            TaskResponse.model_validate(task).model_dump(mode="json") for task in tasks
        ]


@mcp_server.tool()
def create_task(
    title: str,
    description: str | None = None,
    priority: str = "medium",
    status: str = "pending",
    due_date: str | None = None,
) -> dict:
    """Create a new task in the LifeFlow database."""

    task_data = TaskCreate.model_validate(
        {
            "title": title,
            "description": description,
            "priority": priority,
            "status": status,
            "due_date": due_date,
        }
    )

    with SessionLocal() as db:
        task = create_task_service(
            db=db,
            task_data=task_data,
        )

        return TaskResponse.model_validate(task).model_dump(mode="json")


@mcp_server.tool()
def update_task(
    task_id: int,
    title: str | None = None,
    description: str | None = None,
    priority: str | None = None,
    status: str | None = None,
    due_date: str | None = None,
) -> dict:
    """Update an existing task in the LifeFlow database."""

    update_data = {
        "title": title,
        "description": description,
        "priority": priority,
        "status": status,
        "due_date": due_date,
    }

    update_data = {
        field: value for field, value in update_data.items() if value is not None
    }

    task_data = TaskUpdate.model_validate(update_data)

    with SessionLocal() as db:
        task = update_task_service(
            db=db,
            task_id=task_id,
            task_data=task_data,
        )

        return TaskResponse.model_validate(task).model_dump(mode="json")


@mcp_server.tool()
def request_task_deletion(task_id: int) -> dict[str, str]:
    """Request confirmation before deleting an existing task."""

    with SessionLocal() as db:
        task = get_task_service(
            db=db,
            task_id=task_id,
        )

        confirmation = create_pending_confirmation(
            db=db,
            action_type="delete_task",
            target_id=str(task.id),
            action_data={
                "task_id": task.id,
                "title": task.title,
            },
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": (f"Deletion of task '{task.title}' requires your confirmation."),
        }


@mcp_server.tool()
def confirm_task_deletion(
    action_id: str,
    decision: str,
) -> dict[str, str]:
    """Approve or reject a pending task deletion."""

    with SessionLocal() as db:
        confirmation = process_confirmation(
            db=db,
            action_id=action_id,
            decision=decision,
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": (f"Task deletion request has been {confirmation.status}."),
        }


@mcp_server.tool()
def execute_task_deletion(action_id: str) -> dict[str, str]:
    """Execute a task deletion after explicit user approval."""

    with SessionLocal() as db:
        confirmation = execute_confirmed_task_deletion(
            db=db,
            action_id=action_id,
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": "The approved task deletion was executed successfully.",
        }


@mcp_server.tool()
def get_notes(
    skip: int = 0,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Retrieve notes from the LifeFlow database."""

    with SessionLocal() as db:
        notes = get_all_notes_service(
            db=db,
            skip=skip,
            limit=limit,
        )

        return [
            NoteResponse.model_validate(note).model_dump(mode="json") for note in notes
        ]


@mcp_server.tool()
def create_note(
    title: str,
    content: str,
    category: str | None = None,
) -> dict[str, Any]:
    """Create a new note in the LifeFlow database."""

    note_data = NoteCreate.model_validate(
        {
            "title": title,
            "content": content,
            "category": category,
        }
    )

    with SessionLocal() as db:
        note = create_note_service(
            db=db,
            note_data=note_data,
        )

        return NoteResponse.model_validate(note).model_dump(mode="json")


@mcp_server.tool()
def update_note(
    note_id: int,
    title: str | None = None,
    content: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    """Update an existing note in the LifeFlow database."""

    update_data = {
        "title": title,
        "content": content,
        "category": category,
    }

    update_data = {
        field: value for field, value in update_data.items() if value is not None
    }

    note_data = NoteUpdate.model_validate(update_data)

    with SessionLocal() as db:
        note = update_note_service(
            db=db,
            note_id=note_id,
            note_data=note_data,
        )

        return NoteResponse.model_validate(note).model_dump(mode="json")


@mcp_server.tool()
def search_notes(query: str) -> list[dict[str, Any]]:
    """Search notes by title or content."""

    with SessionLocal() as db:
        notes = search_notes_service(
            db=db,
            query=query,
        )

        return [
            NoteResponse.model_validate(note).model_dump(mode="json") for note in notes
        ]


@mcp_server.tool()
def request_note_deletion(note_id: int) -> dict[str, str]:
    """Request confirmation before deleting an existing note."""

    with SessionLocal() as db:
        note = get_note_service(
            db=db,
            note_id=note_id,
        )

        confirmation = create_pending_confirmation(
            db=db,
            action_type="delete_note",
            target_id=str(note.id),
            action_data={
                "note_id": note.id,
                "title": note.title,
            },
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": (f"Deletion of note '{note.title}' requires your confirmation."),
        }


@mcp_server.tool()
def confirm_note_deletion(
    action_id: str,
    decision: str,
) -> dict[str, str]:
    """Approve or reject a pending note deletion."""

    with SessionLocal() as db:
        confirmation = process_confirmation(
            db=db,
            action_id=action_id,
            decision=decision,
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": (f"Note deletion request has been {confirmation.status}."),
        }


@mcp_server.tool()
def execute_note_deletion(action_id: str) -> dict[str, str]:
    """Execute a note deletion after explicit user approval."""

    with SessionLocal() as db:
        confirmation = execute_confirmed_note_deletion(
            db=db,
            action_id=action_id,
        )

        return {
            "action_id": confirmation.action_id,
            "status": confirmation.status,
            "message": "The approved note deletion was executed successfully.",
        }


@mcp_server.resource("lifeflow://tasks")
def get_tasks_resource() -> str:
    """Expose current LifeFlow tasks as an MCP resource."""

    db = SessionLocal()

    try:
        tasks = get_all_tasks_service(db)

        task_data = [
            TaskResponse.model_validate(task).model_dump(mode="json") for task in tasks
        ]

        return json.dumps(task_data, indent=2)

    finally:
        db.close()


@mcp_server.resource("lifeflow://notes")
def get_notes_resource() -> str:
    """Expose current LifeFlow notes as an MCP resource."""

    db = SessionLocal()

    try:
        notes = get_all_notes_service(db)

        note_data = [
            NoteResponse.model_validate(note).model_dump(mode="json") for note in notes
        ]

        return json.dumps(note_data, indent=2)

    finally:
        db.close()


@mcp_server.resource("lifeflow://calendar/events")
def get_calendar_events_resource() -> str:
    """Expose upcoming Google Calendar events as an MCP resource."""

    db = SessionLocal()

    try:
        events = list_calendar_events(db=db, max_results=20)

        return json.dumps(events, indent=2)

    finally:
        db.close()


@mcp_server.prompt()
def daily_planning(
    planning_date: str,
    focus: str = "balanced productivity",
) -> str:
    """Generate a reusable prompt for daily productivity planning."""

    return f"""
    Create a practical daily productivity plan.

    Planning date: {planning_date}
    Main focus: {focus}

    Use the available LifeFlow task and calendar resources
    to understand the user's pending work and scheduled events.

    Your responsibilities:
    1. Identify important pending tasks.
    2. Consider task priorities and due dates.
    3. Account for scheduled calendar events.
    4. Suggest a realistic order for completing tasks.
    5. Include reasonable breaks.
    6. Highlight deadlines and potential scheduling conflicts.

    Do not create, update, or delete any tasks or calendar events.
    Present the final plan in a clear, structured format.
    """


@mcp_server.prompt()
def prioritize_tasks(
    planning_goal: str = "complete the most important work",
) -> str:
    """Generate a reusable prompt for prioritizing LifeFlow tasks."""

    return f"""
    Help the user prioritize their pending LifeFlow tasks.

    Planning goal: {planning_goal}

    Use the available LifeFlow task resource to understand
    the user's current tasks.

    Evaluate tasks using:
    1. Task priority.
    2. Due dates and urgency.
    3. Importance to the user's planning goal.
    4. Dependencies or scheduling constraints, if available.

    Group tasks into:
    - High priority: Address first.
    - Medium priority: Schedule next.
    - Low priority: Complete when time permits.

    Explain why each task belongs in its group.

    Do not create, update, complete, or delete any tasks.
    """


@mcp_server.prompt()
def meeting_preparation(
    meeting_title: str,
    preparation_goal: str = "prepare effectively for the meeting",
) -> str:
    """Generate a reusable prompt for meeting preparation."""

    return f"""
    Help the user prepare for an upcoming meeting.

    Meeting: {meeting_title}
    Preparation goal: {preparation_goal}

    Use the available LifeFlow calendar and notes resources
    to identify relevant meeting information and context.

    Your responsibilities:
    1. Identify the relevant meeting details.
    2. Find useful context from available notes.
    3. Suggest important topics to discuss.
    4. Prepare a list of questions.
    5. Highlight any preparation tasks.
    6. Provide a concise meeting preparation checklist.

    Do not create, update, or delete calendar events, notes, or tasks.
    Clearly distinguish available information from assumptions.
    """


if __name__ == "__main__":
    asyncio.run(
        mcp_server.run_streamable_http_async(
            host="0.0.0.0",
            port=int(os.environ.get("PORT", "8001")),
        )
    )
