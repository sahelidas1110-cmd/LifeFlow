"""Integration tests for the AI Assistant API."""

from unittest.mock import AsyncMock

from lifeflow.backend.api.v1 import ai as ai_api
from lifeflow.backend.schemas.ai import AIChatMessage


def test_chat_with_ai(client, monkeypatch):
    """Test generating an AI response without conversation history."""

    expected_response = "You have three pending tasks."

    mock_generate_response = AsyncMock(return_value=(expected_response, ["Tasks"]))

    monkeypatch.setattr(
        ai_api,
        "generate_ai_response_async",
        mock_generate_response,
    )

    response = client.post(
        "/api/v1/ai/chat",
        json={"message": "Show me my pending tasks."},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": expected_response,
        "resources_used": ["Tasks"],
    }

    mock_generate_response.assert_awaited_once_with(
        message="Show me my pending tasks.",
        conversation_history=[],
    )


def test_chat_with_ai_conversation_history(client, monkeypatch):
    """Test forwarding previous messages to the AI service."""

    expected_response = "I've updated the task description."

    conversation_history = [
        {
            "role": "user",
            "content": "Create a task called Prepare LifeFlow demo.",
        },
        {
            "role": "assistant",
            "content": "Your task has been created.",
        },
    ]

    mock_generate_response = AsyncMock(return_value=(expected_response, []))

    monkeypatch.setattr(
        ai_api,
        "generate_ai_response_async",
        mock_generate_response,
    )

    response = client.post(
        "/api/v1/ai/chat",
        json={
            "message": "Add a description to it.",
            "conversation_history": conversation_history,
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": expected_response,
        "resources_used": [],
    }

    mock_generate_response.assert_awaited_once_with(
        message="Add a description to it.",
        conversation_history=[
            AIChatMessage(
                role="user",
                content="Create a task called Prepare LifeFlow demo.",
            ),
            AIChatMessage(
                role="assistant",
                content="Your task has been created.",
            ),
        ],
    )


def test_chat_with_ai_service_unavailable(client, monkeypatch):
    """Test returning HTTP 503 when the AI service is unavailable."""

    from lifeflow.backend.services.ai_service import AIServiceError

    mock_generate_response = AsyncMock(side_effect=AIServiceError("Internal error"))

    monkeypatch.setattr(
        ai_api,
        "generate_ai_response_async",
        mock_generate_response,
    )

    response = client.post(
        "/api/v1/ai/chat",
        json={"message": "Show my pending tasks."},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "LifeFlow AI is temporarily unavailable. Please try again."
    )
