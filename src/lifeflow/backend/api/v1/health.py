from fastapi import APIRouter

from lifeflow.backend.core.config import settings
from lifeflow.backend.schemas.common import APIResponse

from lifeflow.backend.database.engine import get_database_identity

router = APIRouter()


@router.get(
    "/health",
    tags=["Health"],
    response_model=APIResponse[dict[str, str]],
)
def health_check() -> APIResponse[dict[str, str]]:
    """Check whether the LifeFlow API is running."""

    return APIResponse(
        message="Application health checked successfully.",
        data={
            "status": "healthy",
            "application": settings.app_name,
        },
    )

@router.get("/health/database", tags=["Health"])
def database_health_check() -> dict:
    """Temporarily inspect the active database connection."""

    return get_database_identity()