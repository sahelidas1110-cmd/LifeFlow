from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from lifeflow.backend.api.v1.router import api_router
from lifeflow.backend.core.application import initialize_application
from lifeflow.backend.core.config import settings
from lifeflow.backend.core.constants import (
    API_V1_PREFIX,
    APP_VERSION,
)
from lifeflow.backend.core.exception_handlers import global_exception_handler
from lifeflow.backend.schemas.common import APIResponse

initialize_application()


app = FastAPI(
    title="LifeFlow API",
    description=(
        "LifeFlow is an AI-powered personal productivity platform "
        "that helps manage tasks, notes, calendar events, and "
        "natural-language productivity workflows."
    ),
    version=APP_VERSION,
    docs_url="/docs",
    redoc_url=None,
    openapi_url="/openapi.json",
    contact={
        "name": "LifeFlow API Support",
    },
    openapi_tags=[
        {
            "name": "Health",
            "description": "Application health and availability checks.",
        },
        {
            "name": "Tasks",
            "description": "Create, retrieve, update, and manage tasks.",
        },
        {
            "name": "Notes",
            "description": "Create, retrieve, update, and manage personal notes.",
        },
        {
            "name": "Calendar",
            "description": "Manage Google Calendar events and availability.",
        },
        {
            "name": "AI Assistant",
            "description": "AI-powered productivity assistance and workflows.",
        },
        {
            "name": "Confirmations",
            "description": "Approve or reject pending destructive actions.",
        },
    ],
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret_key,
    same_site="lax",
    https_only=settings.app_env == "production",
)

app.add_exception_handler(Exception, global_exception_handler)

app.include_router(api_router, prefix=API_V1_PREFIX)


@app.get(
    "/",
    tags=["General"],
    response_model=APIResponse[dict[str, str]],
)
def root() -> APIResponse[dict[str, str]]:
    """Return a welcome message."""

    return APIResponse(
        message="Welcome to LifeFlow API.",
        data={
            "status": "running",
            "application": "LifeFlow",
        },
    )
