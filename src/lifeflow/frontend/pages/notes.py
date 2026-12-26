"""Notes page for LifeFlow."""

from urllib.parse import quote

import streamlit as st

from lifeflow.frontend.services.api_client import api_client


def get_notes() -> list[dict]:
    """Retrieve notes from the LifeFlow backend."""

    try:
        response = api_client.get("/notes?skip=0&limit=100")

        if response.get("success"):
            return response.get("data", [])

        st.error(response.get("message", "Unable to retrieve notes."))
        return []

    except Exception as exc:
        st.error(f"Unable to connect to LifeFlow API: {exc}")
        return []


def render_create_note_form() -> None:
    """Render the note creation form."""

    st.subheader("Create a New Note")

    with st.form("create_note_form"):
        title = st.text_input(
            "Note Title",
            max_chars=200,
            placeholder="Enter note title",
        )

        content = st.text_area(
            "Content",
            height=200,
            placeholder="Write your note here...",
        )

        category = st.text_input(
            "Category (Optional)",
            max_chars=50,
            placeholder="e.g. Personal, Work, Learning",
        )

        submitted = st.form_submit_button(
            "Create Note",
            type="primary",
            use_container_width=True,
        )

        if submitted:
            if not title.strip():
                st.error("Note title cannot be empty.")
                return

            if not content.strip():
                st.error("Note content cannot be empty.")
                return

            note_data = {
                "title": title.strip(),
                "content": content.strip(),
                "category": category.strip() or None,
            }

            try:
                response = api_client.post("/notes", note_data)

                if response.get("success"):
                    st.success("Note created successfully!")
                    st.rerun()
                else:
                    st.error(response.get("message", "Unable to create note."))

            except Exception as exc:
                st.error(f"Unable to create note: {exc}")


def render_edit_note_form(note: dict) -> None:
    """Render an expandable form for editing an existing note."""

    with st.expander("Edit Note"):
        with st.form(f"edit_note_form_{note['id']}"):
            title = st.text_input(
                "Note Title",
                value=note["title"],
                max_chars=200,
            )

            content = st.text_area(
                "Content",
                value=note["content"],
                height=200,
            )

            category = st.text_input(
                "Category (Optional)",
                value=note.get("category") or "",
                max_chars=50,
            )

            submitted = st.form_submit_button(
                "Save Changes",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                if not title.strip():
                    st.error("Note title cannot be empty.")
                    return

                if not content.strip():
                    st.error("Note content cannot be empty.")
                    return

                note_data = {
                    "title": title.strip(),
                    "content": content.strip(),
                    "category": category.strip() or None,
                }

                try:
                    response = api_client.patch(
                        f"/notes/{note['id']}",
                        note_data,
                    )

                    if response.get("success"):
                        st.success("Note updated successfully!")
                        st.rerun()
                    else:
                        st.error(response.get("message", "Unable to update note."))

                except Exception as exc:
                    st.error(f"Unable to update note: {exc}")


def request_note_deletion(note_id: int) -> None:
    """Request confirmation before deleting a note."""

    try:
        response = api_client.post(
            f"/notes/{note_id}/request-deletion",
            {},
        )

        if response.get("success"):
            confirmation_data = response.get("data", {})

            st.session_state.pending_note_deletion = {
                "action_id": confirmation_data["action_id"],
                "note_id": note_id,
            }
        else:
            st.error(response.get("message", "Unable to request deletion."))

    except Exception as exc:
        st.error(f"Unable to request note deletion: {exc}")


def render_note_deletion_confirmation() -> None:
    """Render approval and rejection controls for a pending deletion."""

    pending = st.session_state.get("pending_note_deletion")

    if not pending:
        return

    st.warning(
        f"Are you sure you want to delete note #{pending['note_id']}? "
        "This action cannot be undone."
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Confirm Deletion",
            type="primary",
            key="confirm_note_deletion",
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
                    st.session_state.pop("pending_note_deletion", None)
                    st.success("Note deleted successfully!")
                    st.rerun()
                else:
                    st.error(
                        execution_response.get(
                            "message",
                            "Unable to execute deletion.",
                        )
                    )

            except Exception as exc:
                st.error(f"Note deletion failed: {exc}")

    with col2:
        if st.button(
            "Cancel",
            key="cancel_note_deletion",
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
                    st.session_state.pop("pending_note_deletion", None)
                    st.success("Note deletion cancelled.")
                    st.rerun()
                else:
                    st.error(response.get("message", "Unable to cancel deletion."))

            except Exception as exc:
                st.error(f"Unable to cancel deletion: {exc}")


def search_notes(query: str) -> list[dict]:
    """Search notes by title or content."""

    try:
        encoded_query = quote(query.strip(), safe="")

        response = api_client.get(f"/notes/search?query={encoded_query}")

        if response.get("success"):
            return response.get("data", [])

        st.error(response.get("message", "Unable to search notes."))
        return []

    except Exception as exc:
        st.error(f"Unable to search notes: {exc}")
        return []


def render_notes_page() -> None:
    """Render the Notes page."""

    st.title("📝 Notes")
    st.caption("Capture, organize, and revisit your important thoughts.")

    render_create_note_form()
    st.divider()

    st.subheader("All Notes")

    with st.form("note_search_form"):
        search_query = st.text_input(
            "Search Notes",
            placeholder="Search by title or content...",
        )

        search_submitted = st.form_submit_button("Search")

    if search_submitted:
        st.session_state["note_search_query"] = search_query.strip()

    active_query = st.session_state.get("note_search_query", "")

    if active_query:
        col1, col2 = st.columns([4, 1])

        with col1:
            st.caption(f"Search results for: {active_query}")

        with col2:
            if st.button("Clear Search"):
                st.session_state["note_search_query"] = ""
                st.rerun()

        notes = search_notes(active_query)
    else:
        notes = get_notes()

    if not notes:
        st.info(
            "No matching notes found."
            if active_query
            else "No notes available. Create your first note to get started."
        )
    else:
        st.write(f"Showing {len(notes)} notes")

        for note in notes:
            with st.container(border=True):
                st.markdown(f"**{note['title']}**")

                if note.get("category"):
                    st.caption(f"Category: {note['category']}")

                st.write(note["content"])

                st.caption(f"Last updated: {note['updated_at']}")

                render_edit_note_form(note)

                if st.button(
                    "Delete Note",
                    key=f"delete_note_{note['id']}",
                    type="secondary",
                ):
                    request_note_deletion(note["id"])

                pending_deletion = st.session_state.get("pending_note_deletion")

                if pending_deletion and pending_deletion["note_id"] == note["id"]:
                    render_note_deletion_confirmation()


render_notes_page()
