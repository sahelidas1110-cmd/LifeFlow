"""Dashboard page for LifeFlow."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx
import streamlit as st

from lifeflow.frontend.services.api_client import api_client


def get_task_statistics() -> dict:
    """Retrieve tasks and calculate dashboard statistics."""

    response = api_client.get("/tasks")

    if not response.get("success"):
        raise ValueError(response.get("message", "Unable to retrieve tasks."))

    tasks = response.get("data", [])

    return {
        "total": len(tasks),
        "pending": sum(1 for task in tasks if task["status"] == "pending"),
        "completed": sum(1 for task in tasks if task["status"] == "completed"),
        "high_priority": sum(1 for task in tasks if task["priority"] == "high"),
    }


def get_upcoming_deadlines() -> list[dict]:
    """Retrieve pending tasks with upcoming due dates."""

    response = api_client.get("/tasks")

    if not response.get("success"):
        raise ValueError(response.get("message", "Unable to retrieve tasks."))

    tasks = response.get("data", [])
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

    upcoming_tasks = [
        task
        for task in tasks
        if task.get("due_date")
        and task["status"] != "completed"
        and date.fromisoformat(task["due_date"]) >= today
    ]

    return sorted(
        upcoming_tasks,
        key=lambda task: task["due_date"],
    )


def get_recent_notes() -> list[dict]:
    """Retrieve the three most recently updated notes."""

    response = api_client.get(
        "/notes",
        params={"skip": 0, "limit": 100},
    )

    if not response.get("success"):
        raise ValueError(response.get("message", "Unable to retrieve notes."))

    notes = response.get("data", [])

    recent_notes = sorted(
        notes,
        key=lambda note: datetime.fromisoformat(note["updated_at"]),
        reverse=True,
    )

    return recent_notes[:3]


def format_event_time(event: dict) -> str:
    """Format a calendar event's start and end times."""

    start = event.get("start", {})
    end = event.get("end", {})

    if start.get("date"):
        return "All day"

    start_datetime = datetime.fromisoformat(start["dateTime"]).astimezone(
        ZoneInfo("Asia/Kolkata")
    )

    end_datetime = datetime.fromisoformat(end["dateTime"]).astimezone(
        ZoneInfo("Asia/Kolkata")
    )

    return (
        f"{start_datetime.strftime('%I:%M %p')} – {end_datetime.strftime('%I:%M %p')}"
    )


def render_dashboard() -> None:
    """Render the LifeFlow dashboard."""

    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 1.5rem;
                padding-bottom: 1rem;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("🌿 Welcome to LifeFlow")
    st.caption("Your personal productivity overview.")

    st.divider()

    st.subheader("Task Overview")

    try:
        statistics = get_task_statistics()

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Total Tasks", statistics["total"])

        with col2:
            st.metric("Pending Tasks", statistics["pending"])

        with col3:
            st.metric("Completed Tasks", statistics["completed"])

        with col4:
            st.metric("High Priority", statistics["high_priority"])

    except (httpx.HTTPError, ValueError) as error:
        st.error(f"Unable to load task statistics: {error}")
        return

    st.divider()

    left_column, right_column = st.columns([2, 1])

    with left_column:
        st.subheader("📅 Today's Schedule")

        try:
            response = api_client.get("/calendar/events")

            if not response.get("success"):
                raise ValueError(
                    response.get("message", "Unable to retrieve calendar events.")
                )

            events = response.get("data", [])
            today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

            todays_events = []

            for event in events:
                event_start = event.get("start", {})

                if event_start.get("dateTime"):
                    event_date = (
                        datetime.fromisoformat(event_start["dateTime"])
                        .astimezone(ZoneInfo("Asia/Kolkata"))
                        .date()
                    )

                elif event_start.get("date"):
                    event_date = date.fromisoformat(event_start["date"])

                else:
                    continue

                if event_date == today:
                    todays_events.append(event)

            if todays_events:
                todays_events.sort(
                    key=lambda event: event.get("start", {}).get(
                        "dateTime",
                        event.get("start", {}).get("date", ""),
                    )
                )

                for event in todays_events:
                    with st.container(border=True):
                        st.write(f"**{event.get('summary', 'Untitled event')}**")
                        st.caption(format_event_time(event))

                        if event.get("description"):
                            st.write(event["description"])

                        if event.get("htmlLink"):
                            st.link_button(
                                "Open in Google Calendar",
                                event["htmlLink"],
                            )

            else:
                st.success("No calendar events scheduled for today.")

            if st.button("View All Events", use_container_width=True):
                st.switch_page("pages/calendar.py")

        except (httpx.HTTPError, ValueError, KeyError) as error:
            st.error(f"Unable to load calendar events: {error}")

        st.subheader("⏰ Upcoming Deadlines")

        try:
            upcoming_tasks = get_upcoming_deadlines()

            if upcoming_tasks:
                for task in upcoming_tasks:
                    with st.container(border=True):
                        st.write(f"**{task['title']}**")
                        st.caption(
                            f"Due: {task['due_date']} | "
                            f"Priority: {task['priority'].title()}"
                        )
            else:
                st.success("No upcoming task deadlines.")

            if st.button("View All Tasks", use_container_width=True):
                st.switch_page("pages/tasks.py")

        except (httpx.HTTPError, ValueError) as error:
            st.error(f"Unable to load upcoming deadlines: {error}")

    with right_column:
        st.subheader("📝 Recent Notes")

        try:
            recent_notes = get_recent_notes()

            if recent_notes:
                for note in recent_notes:
                    with st.container(border=True):
                        st.write(f"**{note['title']}**")

                        if note.get("category"):
                            st.caption(f"Category: {note['category']}")

                        content_preview = note["content"].strip()

                        if len(content_preview) > 100:
                            content_preview = content_preview[:100] + "..."

                        st.write(content_preview)

            else:
                st.info("No notes created yet.")

            if st.button("View All Notes", use_container_width=True):
                st.switch_page("pages/notes.py")

        except (httpx.HTTPError, ValueError, KeyError) as error:
            st.error(f"Unable to load recent notes: {error}")

        st.subheader("⚡ Quick Actions")

        if st.button("➕ Create New Task", use_container_width=True):
            st.switch_page("pages/tasks.py")

        if st.button("📝 Create New Note", use_container_width=True):
            st.switch_page("pages/notes.py")

        if st.button("📅 Create New Event", use_container_width=True):
            st.switch_page("pages/calendar.py")

        if st.button("🤖 Open AI Assistant", use_container_width=True):
            st.switch_page("pages/ai_assistant.py")


if __name__ == "__main__":
    render_dashboard()
