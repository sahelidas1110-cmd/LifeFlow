"""Integration tests for the AI Assistant API."""

from unittest.mock import AsyncMock

from lifeflow.backend.api.v1 import ai as ai_api


def test_chat_with_ai(client, monkeypatch):
    """Test generating an AI response."""

    expected_response = "You have three pending tasks."

    mock_generate_response = AsyncMock(return_value=expected_response)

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
    }

    mock_generate_response.assert_awaited_once_with("Show me my pending tasks.")
