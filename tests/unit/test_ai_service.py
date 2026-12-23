"""Unit tests for the AI Assistant service."""

from unittest.mock import MagicMock

from lifeflow.backend.services import ai_service


def test_generate_ai_response(monkeypatch):
    """Test generating an AI response."""

    expected_response = "You have three pending tasks."

    mock_client = MagicMock()

    mock_response = MagicMock()
    mock_response.choices[0].message.content = expected_response

    mock_client.chat.completions.create.return_value = mock_response

    monkeypatch.setattr(
        ai_service,
        "get_openai_client",
        lambda: mock_client,
    )

    result = ai_service.generate_ai_response("Show me my pending tasks.")

    assert result == expected_response

    mock_client.chat.completions.create.assert_called_once_with(
        model=ai_service.settings.openai_model,
        messages=[
            {
                "role": "user",
                "content": "Show me my pending tasks.",
            }
        ],
    )
