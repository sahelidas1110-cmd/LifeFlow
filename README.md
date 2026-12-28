# 🌿 LifeFlow — AI-Powered Personal Productivity Platform with MCP Integration

**An AI-powered personal productivity platform that brings task management, notes, calendar scheduling, and intelligent assistance together in one place.**

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-Integration-7B61FF.svg)](https://modelcontextprotocol.io/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B.svg)](https://streamlit.io/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791.svg)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED.svg)](https://www.docker.com/)
[![Render](https://img.shields.io/badge/Render-Deployment-46E3B7.svg?logo=render&logoColor=white)](https://render.com/)

## 🚀 Live Application

**Try LifeFlow:** [https://lifeflow-frontend-bwxw.onrender.com](https://lifeflow-frontend-bwxw.onrender.com)

| Component | URL |
|---|---|
| Frontend | [LifeFlow Application](https://lifeflow-frontend-bwxw.onrender.com) |
| Backend API | [FastAPI Backend](https://lifeflow-backend-yv59.onrender.com) |
| API Documentation | [Swagger UI](https://lifeflow-backend-yv59.onrender.com/docs) |
| MCP Server | [MCP Endpoint](https://lifeflow-mcp.onrender.com/mcp) |

*Note: Render free-tier services may spin down after inactivity, which can increase the initial response time.*

---

## 📌 Project Overview

LifeFlow is an AI-powered personal productivity platform designed to help users manage daily tasks, organize notes, schedule calendar events, and interact with their productivity data through natural language.

The platform integrates the **Model Context Protocol (MCP)** with the OpenAI API to enable AI-assisted productivity workflows.

Unlike a conventional productivity application, LifeFlow provides an AI assistant that can understand user requests, retrieve relevant application context, select appropriate tools, and execute supported operations through MCP.

The backend follows a modular monolithic architecture, while the frontend and MCP server operate as independently deployed services.

## ✨ Core Features

### 1. Dashboard
- Overview of tasks and productivity information.
- Pending, completed, and high-priority task summaries.
- Today's calendar schedule.
- Recent notes.
- Upcoming task deadlines.
- Quick access to common productivity actions.

### 2. Task Management
- Create, view, update, and delete tasks.
- Manage task descriptions and due dates.
- Set task priorities: low, medium, and high.
- Track task statuses: pending, in progress, and completed.
- Organize and monitor daily activities.

### 3. Notes Management
- Create and manage personal notes.
- View and update existing notes.
- Search and retrieve relevant notes.
- Delete notes when they are no longer required.

### 4. Google Calendar Integration
- Connect Google Calendar through OAuth 2.0.
- Retrieve upcoming calendar events.
- Create and update calendar events.
- Check calendar availability.
- Request explicit confirmation before destructive calendar operations.
- Support timezone-aware calendar operations.

### 5. AI Productivity Assistant
Interact with LifeFlow using natural-language instructions.

The AI assistant supports workflows such as:
- Creating and updating tasks.
- Managing task priority, status, and due dates.
- Retrieving task and note information.
- Creating and managing calendar events.
- Understanding follow-up requests using conversation history.
- Using relevant productivity context when responding.
- Executing application tools and communicating their results.

### 6. Model Context Protocol Integration

LifeFlow uses MCP to expose productivity capabilities to the AI assistant through a standardized tool interface.

The MCP server provides:
- Productivity tools for task, note, and calendar operations.
- Resources for retrieving application context.
- Prompts for supported productivity workflows.
- A dedicated MCP client integration in the backend.

### 7. Confirmation-Based Destructive Operations
LifeFlow incorporates a confirmation workflow for sensitive destructive actions.

The workflow separates:
1. Requesting an action.
2. Recording the user's approval or rejection.
3. Executing an approved action.

This ensures that destructive operations are not executed solely on an AI-generated instruction.

---

## 🏗️ System Architecture

LifeFlow is structured into distinct frontend, backend, and MCP services that communicate through clearly defined interfaces and are deployed independently.

```mermaid
flowchart TD
    U[User] --> F[Streamlit Frontend]

    F -->|REST API| B[FastAPI Backend]

    B --> AI[AI Assistant Service]
    AI --> O[OpenAI API]
    AI --> MC[MCP Client]

    MC --> MS[MCP Server]

    MS --> T[Task Services]
    MS --> N[Note Services]
    MS --> C[Calendar Services]

    T --> DB[(PostgreSQL)]
    N --> DB
    C --> DB

    C --> G[Google Calendar API]
```

### Architecture Responsibilities

| Component | Responsibility |
|---|---|
| Streamlit Frontend | User interface and productivity dashboard |
| FastAPI Backend | REST APIs, application logic, and service coordination |
| AI Assistant Service | Natural-language processing and AI tool orchestration |
| OpenAI API | Language understanding and response generation |
| MCP Client | Connects the backend AI service to MCP capabilities |
| MCP Server | Exposes productivity tools, resources, and prompts |
| PostgreSQL | Persistent application data storage |
| Google Calendar API | External calendar integration |
| Alembic | Database schema migrations |
| LangSmith | LLM tracing and observability |

## 🤖 AI Assistant Workflow

The AI assistant uses OpenAI tool calling and MCP integration to connect natural-language requests with application operations.

```mermaid
flowchart TD
    A[User Request] --> B[FastAPI AI Endpoint]
    B --> C[AI Assistant Service]

    C --> D[Retrieve MCP Tools]
    D --> E[Retrieve Relevant Productivity Context]

    E --> F[OpenAI Chat Model]
    F --> G{Tool Required?}

    G -->|No| H[Generate Response]
    G -->|Yes| I[Select MCP Tool]

    I --> J[Execute Tool Through MCP Client]
    J --> K[Receive Tool Result]
    K --> L[Return Result to OpenAI]

    L --> H
    H --> M[Response to User]
```

### Illustrative Example

**User request:**

> Create a high-priority task named "Prepare for Generative AI Interview", set its status to In Progress, and set the due date to December 31, 2026.

**Workflow:**
1. The AI assistant interprets the natural-language request.
2. It identifies the required task-management operation.
3. It selects the appropriate MCP tool.
4. The MCP server executes the operation.
5. The tool result is returned to the AI assistant.
6. The assistant communicates the confirmed outcome to the user.

The AI assistant also supports follow-up instructions, allowing users to modify previously discussed tasks and other productivity records using conversational context.

---

## 🧰 Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.12 |
| Frontend | Streamlit |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| AI Integration | OpenAI API |
| Agent Tool Integration | Model Context Protocol (MCP) |
| Observability | LangSmith |
| Calendar Integration | Google Calendar API |
| Authentication | Google OAuth 2.0 |
| Dependency Management | uv |
| Containerization | Docker, Docker Compose |
| Testing | Pytest |
| Code Quality | Ruff |
| Deployment | Render |

---

## 📁 Project Structure

The project separates frontend, backend, MCP integration, and application testing into modular components.

```text
LifeFlow/
│
├── src/
│   └── lifeflow/
│       │
│       ├── backend/
│       │   ├── api/
│       │   │   └── v1/
│       │   ├── core/
│       │   ├── database/
│       │   ├── integrations/
│       │   │   ├── google_calendar/
│       │   │   ├── mcp/
│       │   │   └── openai/
│       │   ├── models/
│       │   ├── repositories/
│       │   ├── schemas/
│       │   └── services/
│       │
│       ├── frontend/
│       │
│       └── mcp_server/
│
├── alembic/
├── tests/
├── docs/
│   └── screenshots/
│       ├── dashboard.png
│       ├── ai-assistant.png
│       └── calendar.png
│
├── .env.example
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
├── Dockerfile.mcp
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## ⚙️ Local Installation and Setup

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker Desktop
- PostgreSQL (if running without Docker)
- OpenAI API key
- Google OAuth credentials for Calendar integration

### 1. Clone the repository

```bash
git clone https://github.com/sahelidas1110-cmd/LifeFlow.git
cd LifeFlow
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment variables

Create a local `.env` file from the example:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Configure the required values in `.env`.

Typical configuration includes:

- Application environment and timezone.
- PostgreSQL connection settings.
- Application and session secret keys.
- Token encryption key.
- OpenAI API configuration.
- Google OAuth credentials.
- MCP server URL.
- LangSmith tracing configuration, if enabled.

Never commit real credentials or secret values to GitHub.

### 4. Apply database migrations

```bash
uv run alembic upgrade head
```

### 5. Start the application

For the Docker-based local setup:

```bash
docker compose up --build
```

Use the service URLs and ports defined in the project's Docker Compose configuration.

---

## 🔐 Security Considerations

LifeFlow incorporates the following security practices:

- Environment-based application configuration.
- Google OAuth 2.0 for Calendar authorization.
- Encrypted storage of sensitive OAuth tokens.
- Separate configuration for application and session secrets.
- Explicit confirmation before destructive operations.
- Restrictions on AI execution of confirmation-sensitive tools.
- Persistent database-backed application records.

**Security note:** Keep `.env`, API keys, OAuth secrets, database passwords, and encryption keys out of version control.

---

## 🧪 Testing and Verification

LifeFlow uses Pytest for automated testing.

Run the test suite:

```bash
uv run pytest
```

Code quality checks can be performed using Ruff:

```bash
uv run ruff check .
uv run ruff format --check .
```

### Production Verification

The deployed application has been manually verified through its public services.

Verified workflows include:

- Backend health and PostgreSQL connectivity.
- Google Calendar OAuth authorization and callback.
- Calendar connection retrieval.
- Google Calendar event retrieval and creation.
- MCP server initialization and tool execution.
- Backend-to-MCP communication.
- OpenAI API integration.
- AI-powered task creation and updates.
- AI-powered calendar event creation.
- Frontend task and notes operations.
- Conversation history and follow-up interactions.

---

## 🚀 Production Deployment

LifeFlow is deployed on **Render** using separate services.

| Service | Deployment |
|---|---|
| Frontend | Streamlit using Docker |
| Backend | FastAPI using Docker |
| MCP Server | MCP server using Docker |
| Database | Render PostgreSQL |

### Deployment Architecture

The Streamlit frontend communicates with the FastAPI backend using REST APIs.

The backend communicates with the independently deployed MCP server for productivity tool execution.

The PostgreSQL database provides persistent application storage.

External Google Calendar operations are handled through the configured Google OAuth integration.

Production environment variables and credentials are configured through the Render dashboard.

---

## 📸 Application Screenshots

### Dashboard
A centralized overview of tasks, upcoming deadlines, calendar events, and recent notes.

![LifeFlow Dashboard](docs/screenshots/dashboard.png)

### AI Assistant
Interact with LifeFlow using natural language to manage productivity tasks through AI-powered MCP tool execution.

![LifeFlow AI Assistant](docs/screenshots/ai-assistant.png)

### Calendar Management
View and manage scheduled events through Google Calendar integration.

![LifeFlow Calendar](docs/screenshots/calendar.png)

---

## 🔮 Future Enhancements

Potential areas for future development include:

- Advanced AI-powered daily planning.
- Productivity analytics and reporting.
- More intelligent task prioritization.
- Additional external productivity integrations.
- Expanded automated end-to-end testing.

---

## 👩‍💻 Author

**Saheli Das Halder**

GitHub: [@sahelidas1110-cmd](https://github.com/sahelidas1110-cmd)

Project Repository: [LifeFlow on GitHub](https://github.com/sahelidas1110-cmd/LifeFlow)

---

**LifeFlow — Bringing productivity and intelligent assistance together.** 🌿