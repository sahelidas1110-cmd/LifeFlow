"""Tasks page for LifeFlow."""

from datetime import date

import streamlit as st

from lifeflow.frontend.services.api_client import api_client


def get_tasks() -> list[dict]:
    """Retrieve all tasks from the LifeFlow backend."""

    try:
        response = api_client.get("/tasks")

        if response.get("success"):
            return response.get("data", [])

        st.error(response.get("message", "Unable to retrieve tasks."))
        return []

    except Exception as exc:
        st.error(f"Unable to connect to LifeFlow API: {exc}")
        return []


def render_create_task_form() -> None:
    """Render the task creation form."""

    st.subheader("Create a New Task")

    with st.form("create_task_form"):
        title = st.text_input(
            "Task Title",
            max_chars=200,
            placeholder="Enter task title",
        )

        description = st.text_area(
            "Description",
            placeholder="Add task details (optional)",
        )

        col1, col2 = st.columns(2)

        with col1:
            priority = st.selectbox(
                "Priority",
                options=["low", "medium", "high"],
                index=1,
                format_func=str.title,
            )

        with col2:
            status = st.selectbox(
                "Status",
                options=["pending", "in_progress", "completed"],
                index=0,
                format_func=lambda value: value.replace("_", " ").title(),
            )

        due_date = st.date_input(
            "Due Date (Optional)",
            value=None,
            key="task_due_date",
        )

        submitted = st.form_submit_button(
            "Create Task",
            type="primary",
            use_container_width=True,
        )

        if submitted:
            if not title.strip():
                st.error("Task title cannot be empty.")
                return

            task_data = {
                "title": title.strip(),
                "description": description.strip() or None,
                "priority": priority,
                "status": status,
                "due_date": due_date.isoformat() if due_date else None,
            }

            try:
                response = api_client.post("/tasks", task_data)

                if response.get("success"):
                    st.success("Task created successfully!")
                    st.rerun()
                else:
                    st.error(response.get("message", "Unable to create task."))

            except Exception as exc:
                st.error(f"Unable to create task: {exc}")


def render_edit_task_form(task: dict) -> None:
    """Render an expandable form for editing an existing task."""

    with st.expander("Edit Task"):
        existing_due_date = (
            date.fromisoformat(task["due_date"]) if task.get("due_date") else None
        )

        with st.form(f"edit_task_form_{task['id']}"):
            title = st.text_input(
                "Task Title",
                value=task["title"],
                max_chars=200,
            )

            description = st.text_area(
                "Description",
                value=task.get("description") or "",
            )

            col1, col2 = st.columns(2)

            with col1:
                priority = st.selectbox(
                    "Priority",
                    options=["low", "medium", "high"],
                    index=["low", "medium", "high"].index(task["priority"]),
                    format_func=str.title,
                )

            with col2:
                status_options = ["pending", "in_progress", "completed"]

                status = st.selectbox(
                    "Status",
                    options=status_options,
                    index=status_options.index(task["status"]),
                    format_func=lambda value: value.replace("_", " ").title(),
                )

            due_date = st.date_input(
                "Due Date (Optional)",
                value=existing_due_date,
            )

            submitted = st.form_submit_button(
                "Save Changes",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                if not title.strip():
                    st.error("Task title cannot be empty.")
                    return

                task_data = {
                    "title": title.strip(),
                    "description": description.strip() or None,
                    "priority": priority,
                    "status": status,
                    "due_date": due_date.isoformat() if due_date else None,
                }

                try:
                    response = api_client.patch(
                        f"/tasks/{task['id']}",
                        task_data,
                    )

                    if response.get("success"):
                        st.success("Task updated successfully!")
                        st.rerun()
                    else:
                        st.error(response.get("message", "Unable to update task."))

                except Exception as exc:
                    st.error(f"Unable to update task: {exc}")


def request_task_deletion(task_id: int) -> None:
    """Request confirmation before deleting a task."""

    try:
        response = api_client.post(
            f"/tasks/{task_id}/request-deletion",
            {},
        )

        if response.get("success"):
            confirmation_data = response.get("data", {})

            st.session_state.pending_task_deletion = {
                "action_id": confirmation_data["action_id"],
                "task_id": task_id,
            }
        else:
            st.error(response.get("message", "Unable to request deletion."))

    except Exception as exc:
        st.error(f"Unable to request task deletion: {exc}")


def render_task_deletion_confirmation() -> None:
    """Render approval and rejection controls for a pending deletion."""

    pending = st.session_state.get("pending_task_deletion")

    if not pending:
        return

    st.warning(
        f"Are you sure you want to delete task #{pending['task_id']}? "
        "This action cannot be undone."
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Confirm Deletion",
            type="primary",
            key="confirm_task_deletion",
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
                        decision_response.get("message", "Unable to approve deletion.")
                    )
                    return

                execution_response = api_client.post(
                    "/confirmations/execute",
                    {"action_id": action_id},
                )

                if execution_response.get("status") == "executed":
                    st.session_state.pop("pending_task_deletion", None)
                    st.success("Task deleted successfully!")
                    st.rerun()
                else:
                    st.error(
                        execution_response.get(
                            "message",
                            "Unable to execute deletion.",
                        )
                    )

            except Exception as exc:
                st.error(f"Task deletion failed: {exc}")

    with col2:
        if st.button(
            "Cancel",
            key="cancel_task_deletion",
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
                    st.session_state.pop("pending_task_deletion", None)
                    st.success("Task deletion cancelled.")
                    st.rerun()
                else:
                    st.error(response.get("message", "Unable to cancel deletion."))

            except Exception as exc:
                st.error(f"Unable to cancel deletion: {exc}")


def render_tasks_page() -> None:
    """Render the Tasks page."""

    st.title("☑️ Tasks")
    st.caption("Create, organize, and track your daily tasks.")

    render_create_task_form()

    st.divider()

    tasks = get_tasks()

    st.subheader("All Tasks")

    if not tasks:
        st.info("No tasks available. Create your first task to get started.")
        return

    st.write(f"Total tasks: {len(tasks)}")

    col1, col2 = st.columns(2)

    with col1:
        selected_status = st.selectbox(
            "Filter by Status",
            options=["all", "pending", "in_progress", "completed"],
            format_func=lambda value: (
                "All Statuses" if value == "all" else value.replace("_", " ").title()
            ),
        )

    with col2:
        selected_priority = st.selectbox(
            "Filter by Priority",
            options=["all", "low", "medium", "high"],
            format_func=lambda value: (
                "All Priorities" if value == "all" else value.title()
            ),
        )

    filtered_tasks = [
        task
        for task in tasks
        if (selected_status == "all" or task["status"] == selected_status)
        and (selected_priority == "all" or task["priority"] == selected_priority)
    ]

    st.caption(f"Showing {len(filtered_tasks)} of {len(tasks)} tasks.")

    for task in filtered_tasks:
        with st.container(border=True):
            st.markdown(f"**{task['title']}**")

            if task.get("description"):
                st.write(task["description"])

            col1, col2, col3 = st.columns(3)

            col1.write(f"Priority: {task['priority'].title()}")
            col2.write(f"Status: {task['status'].replace('_', ' ').title()}")
            col3.write(f"Due date: {task.get('due_date') or 'Not set'}")

            render_edit_task_form(task)

            if st.button(
                "Delete Task",
                key=f"delete_task_{task['id']}",
                type="secondary",
            ):
                request_task_deletion(task["id"])

            pending_deletion = st.session_state.get("pending_task_deletion")

            if pending_deletion and pending_deletion["task_id"] == task["id"]:
                render_task_deletion_confirmation()


render_tasks_page()
