"""Main entry point for the LifeFlow Streamlit application."""

import streamlit as st


def main() -> None:
    """Configure and run LifeFlow navigation."""

    st.set_page_config(
        page_title="LifeFlow",
        page_icon="🌿",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    dashboard = st.Page(
        "pages/dashboard.py",
        title="Dashboard",
        icon=":material/dashboard:",
        default=True,
    )

    tasks = st.Page(
        "pages/tasks.py",
        title="Tasks",
        icon=":material/task_alt:",
    )

    notes = st.Page(
        "pages/notes.py",
        title="Notes",
        icon=":material/note:",
    )

    calendar = st.Page(
        "pages/calendar.py",
        title="Calendar",
        icon=":material/calendar_month:",
    )

    ai_assistant = st.Page(
        "pages/ai_assistant.py",
        title="AI Assistant",
        icon=":material/smart_toy:",
    )

    navigation = st.navigation(
        {
            "WORKSPACE": [
                dashboard,
                tasks,
                notes,
                calendar,
            ],
            "AI TOOLS": [
                ai_assistant,
            ],
        }
    )

    with st.sidebar:
        st.title("🌿 LifeFlow")
        st.caption("Your Personal Productivity Assistant")
        st.divider()

    navigation.run()


if __name__ == "__main__":
    main()
