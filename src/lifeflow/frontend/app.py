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
        [dashboard, tasks, notes, calendar, ai_assistant],
        position="hidden",
    )

    with st.sidebar:
        st.title("🌿 LifeFlow")
        st.caption("Your Personal Productivity Assistant")

        st.divider()

        st.caption("WORKSPACE")

        st.page_link(dashboard, label="Dashboard", icon=":material/dashboard:")
        st.page_link(tasks, label="Tasks", icon=":material/task_alt:")
        st.page_link(notes, label="Notes", icon=":material/note:")
        st.page_link(
            calendar,
            label="Calendar",
            icon=":material/calendar_month:",
        )

        st.divider()

        st.caption("AI TOOLS")

        st.page_link(
            ai_assistant,
            label="AI Assistant",
            icon=":material/smart_toy:",
        )

    navigation.run()


if __name__ == "__main__":
    main()
