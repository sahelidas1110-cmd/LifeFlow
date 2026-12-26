"""AI Assistant API endpoints."""

from fastapi import APIRouter, HTTPException, status

from lifeflow.backend.schemas.ai import AIChatRequest, AIChatResponse
from lifeflow.backend.services.ai_service import (
    AIServiceError,
    generate_ai_response_async,
)

ai_router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@ai_router.post("/chat", response_model=AIChatResponse)
async def chat_with_ai(request: AIChatRequest) -> AIChatResponse:
    """Generate an AI response using the LifeFlow MCP tools."""

    try:
        response, resources_used = await generate_ai_response_async(
            message=request.message,
            conversation_history=request.conversation_history,
        )
    except AIServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LifeFlow AI is temporarily unavailable. Please try again.",
        ) from exc

    return AIChatResponse(
        message=response,
        resources_used=resources_used,
    )
