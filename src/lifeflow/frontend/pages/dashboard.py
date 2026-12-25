"""Dashboard page for LifeFlow."""

from datetime import date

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
    today = date.today()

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


def render_dashboard() -> None:
    """Render the LifeFlow dashboard."""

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

            if events:
                st.info(
                    f"{len(events)} calendar event(s) retrieved. "
                    "Event display will be added after inspecting the event structure."
                )
            else:
                st.success("No upcoming calendar events.")

        except (httpx.HTTPError, ValueError) as error:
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

        except (httpx.HTTPError, ValueError) as error:
            st.error(f"Unable to load upcoming deadlines: {error}")

    with right_column:
        st.subheader("📝 Recent Notes")
        st.info("Your recently created notes will appear here.")

        st.subheader("⚡ Quick Actions")

        if st.button("➕ Create New Task", use_container_width=True):
            st.switch_page("pages/tasks.py")

        if st.button("📝 Create New Note", use_container_width=True):
            st.switch_page("pages/notes.py")

        if st.button("🤖 Open AI Assistant", use_container_width=True):
            st.switch_page("pages/ai_assistant.py")


render_dashboard()
