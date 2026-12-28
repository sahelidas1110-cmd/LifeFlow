import os
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

from lifeflow.frontend.services.api_client import api_client


def get_calendar_events(
    start_datetime: datetime | None = None,
    end_datetime: datetime | None = None,
) -> list[dict]:
    """Retrieve calendar events within an optional date range."""

    try:
        params = {}

        if start_datetime:
            params["start_datetime"] = start_datetime.isoformat()

        if end_datetime:
            params["end_datetime"] = end_datetime.isoformat()

        response = api_client.get(
            "/calendar/events",
            params=params,
        )

        if response.get("success"):
            return response.get("data", [])

        st.error(response.get("message", "Unable to retrieve calendar events."))
        return []

    except Exception as exc:
        st.error(f"Unable to connect to LifeFlow API: {exc}")
        return []


def render_create_event_form() -> None:
    """Render the Google Calendar event creation form."""

    st.subheader("Create a New Event")

    with st.form("create_calendar_event_form"):
        summary = st.text_input(
            "Event Title",
            max_chars=200,
            placeholder="Enter event title",
        )

        description = st.text_area(
            "Description",
            placeholder="Add event details (optional)",
        )

        st.markdown("**Event Start**")

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                value=datetime.now().astimezone().date(),
                key="create_event_start_date",
            )

        with col2:
            start_time = st.time_input(
                "Start Time",
                value=time(9, 0),
                key="create_event_start_time",
            )

        st.markdown("**Event End**")

        col3, col4 = st.columns(2)

        with col3:
            end_date = st.date_input(
                "End Date",
                value=start_date,
                key="create_event_end_date",
            )

        with col4:
            end_time = st.time_input(
                "End Time",
                value=time(10, 0),
                key="create_event_end_time",
            )

        submitted = st.form_submit_button(
            "Create Event",
            type="primary",
            use_container_width=True,
        )

        if submitted:
            if not summary.strip():
                st.error("Event title cannot be empty.")
                return

            timezone = ZoneInfo("Asia/Kolkata")

            start_datetime = datetime.combine(
                start_date,
                start_time,
                tzinfo=timezone,
            )

            end_datetime = datetime.combine(
                end_date,
                end_time,
                tzinfo=timezone,
            )

            if end_datetime <= start_datetime:
                st.error("End time must be after start time.")
                return

            event_data = {
                "summary": summary.strip(),
                "description": description.strip() or None,
                "start_datetime": start_datetime.isoformat(),
                "end_datetime": end_datetime.isoformat(),
                "time_zone": "Asia/Kolkata",
            }

            try:
                response = api_client.post(
                    "/calendar/events",
                    event_data,
                )

                if response.get("success"):
                    st.success("Calendar event created successfully!")
                    st.rerun()
                else:
                    st.error(response.get("message", "Unable to create event."))

            except Exception as exc:
                st.error(f"Unable to create calendar event: {exc}")


def render_edit_calendar_event_form(event: dict) -> None:
    """Render an expandable form for editing a calendar event."""

    start_value = event.get("start", {}).get("dateTime")
    end_value = event.get("end", {}).get("dateTime")

    if not start_value or not end_value:
        st.warning("Editing all-day events is not supported yet.")
        return

    existing_start = datetime.fromisoformat(start_value)
    existing_end = datetime.fromisoformat(end_value)

    with st.expander("Edit Event"):
        with st.form(f"edit_calendar_event_{event['id']}"):
            summary = st.text_input(
                "Event Title",
                value=event.get("summary", ""),
                max_chars=200,
            )

            description = st.text_area(
                "Description",
                value=event.get("description") or "",
            )

            st.markdown("**Event Start**")

            col1, col2 = st.columns(2)

            with col1:
                start_date = st.date_input(
                    "Start Date",
                    value=existing_start.date(),
                )

            with col2:
                start_time = st.time_input(
                    "Start Time",
                    value=existing_start.time().replace(tzinfo=None),
                )

            st.markdown("**Event End**")

            col3, col4 = st.columns(2)

            with col3:
                end_date = st.date_input(
                    "End Date",
                    value=existing_end.date(),
                )

            with col4:
                end_time = st.time_input(
                    "End Time",
                    value=existing_end.time().replace(tzinfo=None),
                )

            submitted = st.form_submit_button(
                "Save Changes",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                if not summary.strip():
                    st.error("Event title cannot be empty.")
                    return

                start_datetime = datetime.combine(
                    start_date,
                    start_time,
                    tzinfo=ZoneInfo("Asia/Kolkata"),
                )

                end_datetime = datetime.combine(
                    end_date,
                    end_time,
                    tzinfo=ZoneInfo("Asia/Kolkata"),
                )

                if end_datetime <= start_datetime:
                    st.error("End time must be after start time.")
                    return

                event_data = {
                    "summary": summary.strip(),
                    "description": description.strip() or None,
                    "start_datetime": start_datetime.isoformat(),
                    "end_datetime": end_datetime.isoformat(),
                    "time_zone": "Asia/Kolkata",
                }

                try:
                    response = api_client.patch(
                        f"/calendar/events/{event['id']}",
                        event_data,
                    )

                    if response.get("success"):
                        st.success("Calendar event updated successfully!")
                        st.rerun()
                    else:
                        st.error(response.get("message", "Unable to update event."))

                except Exception as exc:
                    st.error(f"Unable to update calendar event: {exc}")


def render_calendar_event_deletion_confirmation() -> None:
    """Render approval and rejection controls for a pending event deletion."""

    pending = st.session_state.get("pending_calendar_event_deletion")

    if not pending:
        return

    st.warning(
        f"Are you sure you want to delete "
        f"'{pending['summary']}'? This action cannot be undone."
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Confirm Deletion",
            type="primary",
            key="confirm_calendar_event_deletion",
            use_container_width=True,
        ):
            try:
                action_id = pending["action_id"]

                decision_response = api_client.post(
                    "/confirmations/decision",
                    {
                        "action_id": action_id,
                        "decision": "approved",
                    },
                )

                if decision_response.get("status") != "approved":
                    st.error(
                        decision_response.get(
                            "message",
                            "Unable to approve deletion.",
                        )
                    )
                    return

                execution_response = api_client.post(
                    "/confirmations/execute",
                    {"action_id": action_id},
                )

                if execution_response.get("status") == "executed":
                    st.session_state.pop(
                        "pending_calendar_event_deletion",
                        None,
                    )
                    st.success("Calendar event deleted successfully!")
                    st.rerun()
                else:
                    st.error(
                        execution_response.get(
                            "message",
                            "Unable to execute deletion.",
                        )
                    )

            except Exception as exc:
                st.error(f"Calendar event deletion failed: {exc}")

    with col2:
        if st.button(
            "Cancel",
            key="cancel_calendar_event_deletion",
            use_container_width=True,
        ):
            try:
                response = api_client.post(
                    "/confirmations/decision",
                    {
                        "action_id": pending["action_id"],
                        "decision": "rejected",
                    },
                )

                if response.get("status") == "rejected":
                    st.session_state.pop(
                        "pending_calendar_event_deletion",
                        None,
                    )
                    st.success("Calendar event deletion cancelled.")
                    st.rerun()
                else:
                    st.error(
                        response.get(
                            "message",
                            "Unable to cancel deletion.",
                        )
                    )

            except Exception as exc:
                st.error(f"Unable to cancel deletion: {exc}")


def request_calendar_event_deletion(event: dict) -> None:
    """Request confirmation before deleting a calendar event."""

    try:
        response = api_client.delete(f"/calendar/events/{event['id']}")

        if response.get("success"):
            confirmation_data = response.get("data", {})

            st.session_state["pending_calendar_event_deletion"] = {
                "action_id": confirmation_data["action_id"],
                "event_id": event["id"],
                "summary": event.get("summary", "Untitled Event"),
            }

            st.rerun()

        else:
            st.error(
                response.get(
                    "message",
                    "Unable to request calendar event deletion.",
                )
            )

    except Exception as exc:
        st.error(f"Unable to request event deletion: {exc}")


def render_calendar_availability_form() -> None:
    """Render a form for checking calendar availability."""

    st.subheader("Check Calendar Availability")

    with st.form("calendar_availability_form"):
        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                value=datetime.now().astimezone().date(),
                key="availability_start_date",
            )

            start_time = st.time_input(
                "Start Time",
                value=time(9, 0),
                key="availability_start_time",
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value=start_date,
                key="availability_end_date",
            )

            end_time = st.time_input(
                "End Time",
                value=time(10, 0),
                key="availability_end_time",
            )

        submitted = st.form_submit_button(
            "Check Availability",
            type="primary",
            use_container_width=True,
        )

        if submitted:
            timezone = ZoneInfo("Asia/Kolkata")

            start_datetime = datetime.combine(
                start_date,
                start_time,
                tzinfo=timezone,
            )

            end_datetime = datetime.combine(
                end_date,
                end_time,
                tzinfo=timezone,
            )

            if end_datetime <= start_datetime:
                st.error("End time must be after start time.")
                return

            availability_data = {
                "start_datetime": start_datetime.isoformat(),
                "end_datetime": end_datetime.isoformat(),
            }

            try:
                response = api_client.post(
                    "/calendar/availability",
                    availability_data,
                )

                if response.get("success"):
                    st.session_state["calendar_availability_result"] = response.get(
                        "data", {}
                    )
                else:
                    st.error(
                        response.get(
                            "message",
                            "Unable to check calendar availability.",
                        )
                    )

            except Exception as exc:
                st.error(f"Unable to check availability: {exc}")


def render_calendar_availability_result() -> None:
    """Display the result of a calendar availability check."""

    result = st.session_state.get("calendar_availability_result")

    if not result:
        return

    st.divider()
    st.subheader("Availability Result")

    errors = result.get("errors", [])

    if errors:
        st.error("Google Calendar returned availability errors.")
        st.write(errors)
        return

    busy_periods = result.get("busy", [])

    if not busy_periods:
        st.success("Your calendar is free during the selected time slot!")
        return

    st.warning("You have existing calendar commitments during this period.")

    for period in busy_periods:
        busy_start = datetime.fromisoformat(period["start"]).astimezone(
            ZoneInfo("Asia/Kolkata")
        )

        busy_end = datetime.fromisoformat(period["end"]).astimezone(
            ZoneInfo("Asia/Kolkata")
        )

        with st.container(border=True):
            st.write(f"**Busy from:** {busy_start.strftime('%d %b %Y, %I:%M %p')}")
            st.write(f"**Busy until:** {busy_end.strftime('%d %b %Y, %I:%M %p')}")


def render_calendar_events() -> None:
    """Display calendar events within a selected date range."""

    st.subheader("Calendar Events")

    today = datetime.now().astimezone().date()

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start Date",
            value=today,
            key="calendar_start_date",
        )

    with col2:
        end_date = st.date_input(
            "End Date",
            value=today + timedelta(days=7),
            min_value=start_date,
            key="calendar_end_date",
        )

    if end_date < start_date:
        st.error("End date must be on or after the start date.")
        return

    start_datetime = datetime.combine(
        start_date,
        time.min,
    ).astimezone()

    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
    ).astimezone()

    events = get_calendar_events(
        start_datetime=start_datetime,
        end_datetime=end_datetime,
    )

    if not events:
        st.info("No events found in the selected date range.")
        return

    st.write(f"Showing {len(events)} events.")

    for event in events:
        with st.container(border=True):
            st.markdown(f"**{event.get('summary', 'Untitled Event')}**")

            if event.get("description"):
                st.write(event["description"])

            start = event.get("start", {})
            end = event.get("end", {})

            start_value = start.get("dateTime")
            end_value = end.get("dateTime")

            if start_value and end_value:
                start_time = datetime.fromisoformat(start_value)
                end_time = datetime.fromisoformat(end_value)

                col1, col2 = st.columns(2)

                col1.write(f"**Start:** {start_time.strftime('%d %b %Y, %I:%M %p')}")

                col2.write(f"**End:** {end_time.strftime('%d %b %Y, %I:%M %p')}")

            if event.get("htmlLink"):
                st.link_button(
                    "Open in Google Calendar",
                    event["htmlLink"],
                )

            render_edit_calendar_event_form(event)

            if st.button(
                "Delete Event",
                key=f"delete_calendar_event_{event['id']}",
                type="secondary",
            ):
                request_calendar_event_deletion(event)

            pending_deletion = st.session_state.get("pending_calendar_event_deletion")

            if pending_deletion and pending_deletion["event_id"] == event["id"]:
                render_calendar_event_deletion_confirmation()


def render_google_calendar_connection() -> bool:
    """Display Google Calendar connection status and authorization option."""

    st.subheader("Google Calendar Connection")

    try:
        response = api_client.get("/calendar/connection")
        connection_data = response.get("data", {})

        if connection_data.get("connected"):
            google_email = connection_data.get("google_email")

            st.success(f"Google Calendar connected: {google_email}")
            return True

        st.warning("Google Calendar is not connected.")
        st.link_button(
            "Connect Google Calendar",
            (
                f"{os.getenv('LIFEFLOW_BACKEND_PUBLIC_URL', 'http://localhost:8000').rstrip('/')}"
                "/api/v1/calendar/authorize"
            ),
            type="primary",
            use_container_width=True,
        )
        return False

    except Exception as exc:
        st.error(f"Unable to retrieve Google Calendar connection status: {exc}")
        return False
    

def render_calendar_page() -> None:
    """Render the Calendar page."""

    st.title("📅 Calendar")
    st.caption("View and manage your Google Calendar events.")

    render_google_calendar_connection()

    st.divider()

    render_create_event_form()

    st.divider()

    render_calendar_events()

    st.divider()

    render_calendar_availability_form()

    render_calendar_availability_result()


render_calendar_page()
