"""AI Assistant API endpoints."""

from fastapi import APIRouter

from lifeflow.backend.schemas.ai import AIChatRequest, AIChatResponse
from lifeflow.backend.services.ai_service import generate_ai_response

ai_router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@ai_router.post("/chat", response_model=AIChatResponse)
def chat_with_ai(request: AIChatRequest) -> AIChatResponse:
    """Generate an AI response to the user's message."""

    response = generate_ai_response(request.message)

    return AIChatResponse(message=response)
