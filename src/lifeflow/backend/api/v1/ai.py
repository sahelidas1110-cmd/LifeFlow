"""AI Assistant API endpoints."""

from fastapi import APIRouter

from lifeflow.backend.schemas.ai import AIChatRequest, AIChatResponse
from lifeflow.backend.services.ai_service import generate_ai_response_async

ai_router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@ai_router.post("/chat", response_model=AIChatResponse)
async def chat_with_ai(request: AIChatRequest) -> AIChatResponse:
    """Generate an AI response using the LifeFlow MCP tools."""

    response = await generate_ai_response_async(
        message=request.message,
        conversation_history=request.conversation_history,
    )

    return AIChatResponse(message=response)
