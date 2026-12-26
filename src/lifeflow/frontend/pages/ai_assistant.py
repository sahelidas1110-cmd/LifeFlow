"""LifeFlow AI Assistant page."""

import streamlit as st

from lifeflow.frontend.services.api_client import api_client


def set_pending_prompt(message: str) -> None:
    """Store a productivity shortcut message for the AI Assistant."""

    st.session_state["pending_ai_message"] = message


def render_context_used(resources: list[str]) -> None:
    """Display the MCP resources used for an AI response."""

    if resources:
        resource_names = " · ".join(resources)
        st.caption(f"📚 Context used: {resource_names}")


def render_ai_assistant_page() -> None:
    """Render the AI Assistant chat interface."""

    st.title("🤖 AI Assistant")

    st.caption(
        "Your personal productivity assistant. "
        "Manage tasks, notes, and calendar using natural language."
    )

    st.subheader("Productivity Shortcuts")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.button(
            "📅 Plan My Day",
            use_container_width=True,
            on_click=set_pending_prompt,
            args=("Plan my day",),
        )

    with col2:
        st.button(
            "📋 Prioritize Tasks",
            use_container_width=True,
            on_click=set_pending_prompt,
            args=("Prioritize my tasks",),
        )

    with col3:
        st.button(
            "🤝 Prepare for Meeting",
            use_container_width=True,
            on_click=set_pending_prompt,
            args=("Help me prepare for a meeting",),
        )

    if "ai_chat_history" not in st.session_state:
        st.session_state.ai_chat_history = []

    for message in st.session_state.ai_chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message["role"] == "assistant":
                render_context_used(message.get("resources_used", []))

    user_message = st.chat_input(
        "Ask LifeFlow anything...",
        max_chars=4000,
    )

    if not user_message:
        user_message = st.session_state.pop("pending_ai_message", None)

    if user_message:
        st.session_state.ai_chat_history.append(
            {
                "role": "user",
                "content": user_message,
            }
        )

        with st.chat_message("user"):
            st.markdown(user_message)

        with st.chat_message("assistant"):
            with st.spinner("LifeFlow is thinking..."):
                try:
                    response = api_client.post(
                        "/ai/chat",
                        {
                            "message": user_message,
                            "conversation_history": [
                                {
                                    "role": message["role"],
                                    "content": message["content"],
                                }
                                for message in st.session_state.ai_chat_history[:-1]
                            ][-20:],
                        },
                    )

                    assistant_message = response.get(
                        "message",
                        "I couldn't generate a response.",
                    )

                    resources_used = response.get("resources_used", [])

                    st.markdown(assistant_message)
                    render_context_used(resources_used)

                    st.session_state.ai_chat_history.append(
                        {
                            "role": "assistant",
                            "content": assistant_message,
                            "resources_used": resources_used,
                        }
                    )

                except Exception:
                    st.error(
                        "Unable to connect to LifeFlow AI. "
                        "Please check your connection and try again."
                    )


render_ai_assistant_page()
