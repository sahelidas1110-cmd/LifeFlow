"""Unit tests for the AI Assistant service."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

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


def test_generate_ai_response_async_without_tool_calls(monkeypatch):
    """Test generating an AI response when no MCP tool is needed."""

    expected_response = "Hello! How can I help you?"

    mock_openai_client = MagicMock()

    mock_response = MagicMock()
    mock_response.choices[0].message.content = expected_response
    mock_response.choices[0].message.tool_calls = None

    mock_openai_client.chat.completions.create = AsyncMock(return_value=mock_response)

    mock_openai_context = MagicMock()
    mock_openai_context.__aenter__ = AsyncMock(return_value=mock_openai_client)
    mock_openai_context.__aexit__ = AsyncMock(return_value=None)

    mock_mcp_client = MagicMock()
    mock_mcp_client.list_tools = AsyncMock(return_value=MagicMock(tools=[]))

    mock_mcp_context = MagicMock()
    mock_mcp_context.__aenter__ = AsyncMock(return_value=mock_mcp_client)
    mock_mcp_context.__aexit__ = AsyncMock(return_value=None)

    monkeypatch.setattr(
        ai_service,
        "get_async_openai_client",
        lambda: mock_openai_context,
    )

    monkeypatch.setattr(
        ai_service,
        "create_mcp_client",
        lambda: mock_mcp_context,
    )

    result = asyncio.run(ai_service.generate_ai_response_async("Hello!"))

    assert result == expected_response

    mock_mcp_client.list_tools.assert_awaited_once()
    mock_openai_client.chat.completions.create.assert_awaited_once()


def test_generate_ai_response_async_executes_mcp_tool(monkeypatch):
    """Test that the AI service executes an MCP tool and uses its result."""

    expected_response = "You have two pending tasks."

    # Mock OpenAI tool call
    mock_tool_call = MagicMock()
    mock_tool_call.id = "call_test_123"
    mock_tool_call.function.name = "get_tasks"
    mock_tool_call.function.arguments = "{}"

    mock_assistant_message = MagicMock()
    mock_assistant_message.tool_calls = [mock_tool_call]
    mock_assistant_message.model_dump.return_value = {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call_test_123",
                "type": "function",
                "function": {
                    "name": "get_tasks",
                    "arguments": "{}",
                },
            }
        ],
    }

    # First response requests an MCP tool.
    tool_call_response = MagicMock()
    tool_call_response.choices[0].message = mock_assistant_message

    # Second response contains the final answer.
    final_response = MagicMock()
    final_response.choices[0].message.tool_calls = None
    final_response.choices[0].message.content = expected_response

    mock_openai_client = MagicMock()
    mock_openai_client.chat.completions.create = AsyncMock(
        side_effect=[tool_call_response, final_response]
    )

    mock_openai_context = MagicMock()
    mock_openai_context.__aenter__ = AsyncMock(return_value=mock_openai_client)
    mock_openai_context.__aexit__ = AsyncMock(return_value=None)

    # Mock MCP client.
    mock_mcp_client = MagicMock()
    mock_mcp_client.list_tools = AsyncMock(return_value=MagicMock(tools=[MagicMock()]))

    mock_mcp_context = MagicMock()
    mock_mcp_context.__aenter__ = AsyncMock(return_value=mock_mcp_client)
    mock_mcp_context.__aexit__ = AsyncMock(return_value=None)

    mock_execute_tool = AsyncMock(return_value='{"tasks": ["Task 1", "Task 2"]}')

    monkeypatch.setattr(
        ai_service,
        "get_async_openai_client",
        lambda: mock_openai_context,
    )

    monkeypatch.setattr(
        ai_service,
        "create_mcp_client",
        lambda: mock_mcp_context,
    )

    monkeypatch.setattr(
        ai_service,
        "convert_mcp_tools_to_openai",
        lambda tools: [{"type": "function"}],
    )

    monkeypatch.setattr(
        ai_service,
        "execute_mcp_tool",
        mock_execute_tool,
    )

    result = asyncio.run(
        ai_service.generate_ai_response_async("Show me my pending tasks.")
    )

    assert result == expected_response

    mock_mcp_client.list_tools.assert_awaited_once()

    mock_execute_tool.assert_awaited_once_with(
        mock_mcp_client,
        "get_tasks",
        {},
    )

    assert mock_openai_client.chat.completions.create.await_count == 2
