import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from lifeflow.backend.core.constants import (
    DEFAULT_ERROR_MESSAGE,
    INTERNAL_SERVER_ERROR_CODE,
)

logger = logging.getLogger("lifeflow")


async def global_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected application exceptions."""

    logger.exception(
        "Unhandled exception occurred while processing %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": DEFAULT_ERROR_MESSAGE,
            "error_code": INTERNAL_SERVER_ERROR_CODE,
        },
    )
