"""LifeFlow AI Assistant page."""

import streamlit as st

from lifeflow.frontend.services.api_client import api_client


def render_ai_assistant_page() -> None:
    """Render the AI Assistant chat interface."""

    st.title("🤖 AI Assistant")
    st.caption(
        "Your personal productivity assistant. "
        "Manage tasks, notes, and calendar using natural language."
    )

    if "ai_chat_history" not in st.session_state:
        st.session_state.ai_chat_history = []

    # Display conversation history.
    for message in st.session_state.ai_chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Accept a new user message.
    user_message = st.chat_input(
        "Ask LifeFlow anything...",
        max_chars=4000,
    )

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

                    if response.get("success"):
                        response_data = response.get("data", {})
                        assistant_message = response_data.get(
                            "message",
                            "I couldn't generate a response.",
                        )
                    else:
                        assistant_message = response.get(
                            "message",
                            "Unable to process your request.",
                        )

                except Exception as exc:
                    assistant_message = f"Unable to connect to LifeFlow AI: {exc}"

            st.markdown(assistant_message)

        st.session_state.ai_chat_history.append(
            {
                "role": "assistant",
                "content": assistant_message,
            }
        )


render_ai_assistant_page()
