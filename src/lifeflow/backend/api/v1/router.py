from fastapi import APIRouter

from lifeflow.backend.api.v1.ai import ai_router
from lifeflow.backend.api.v1.calendar import calendar_router
from lifeflow.backend.api.v1.confirmations import confirmation_router
from lifeflow.backend.api.v1.health import router as health_router
from lifeflow.backend.api.v1.notes import router as notes_router
from lifeflow.backend.api.v1.tasks import router as tasks_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(tasks_router)
api_router.include_router(notes_router)
api_router.include_router(calendar_router)
api_router.include_router(ai_router)
api_router.include_router(confirmation_router)
