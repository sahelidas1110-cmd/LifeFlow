# LifeFlow — AI-Powered Personal Productivity Platform

LifeFlow is an AI-powered personal productivity platform designed to help users manage daily tasks, organize notes, schedule calendar events, and interact with their productivity data through natural language.

The platform integrates the Model Context Protocol (MCP) with OpenAI to enable AI-assisted productivity workflows.

## Core Features

- **Dashboard:** Overview of tasks, calendar events, deadlines, and recent notes.
- **Task Management:** Create, update, delete, filter, and track tasks.
- **Google Calendar Integration:** View and manage calendar events through Google Calendar.
- **Notes Management:** Create, edit, search, and organize personal notes.
- **AI Assistant:** Interact with LifeFlow using natural language.
- **MCP Integration:** Expose productivity capabilities through MCP Tools, Resources, and Prompts.

## Technology Stack

- Python 3.12+
- Streamlit
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Model Context Protocol (MCP)
- OpenAI API
- Google Calendar API
- Pytest
- Ruff
- Docker
- Render

## Architecture

LifeFlow follows a modular monolithic architecture.

The Streamlit frontend communicates with the FastAPI backend through REST APIs. The backend manages application services and persistent data. An independent MCP server exposes productivity capabilities to compatible AI clients.

The AI integration uses an MCP client and OpenAI to understand natural-language requests and execute appropriate productivity operations.

## Project Status

Currently under development.

## Project Structure

The project is organized into frontend, backend, MCP server, AI integration, tests, and documentation modules.

## License

To be decided.
