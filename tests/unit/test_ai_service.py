"""Unit tests for the AI Assistant service."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from lifeflow.backend.schemas.ai import AIChatMessage
from lifeflow.backend.services import ai_service


def test_generate_ai_response(monkeypatch):
    """Test generating a synchronous AI response."""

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
    """Test AI response with conversation history and no MCP tool calls."""

    expected_response = "I've updated the task description."

    conversation_history = [
        AIChatMessage(
            role="user",
            content="Create a task called Prepare LifeFlow demo.",
        ),
        AIChatMessage(
            role="assistant",
            content="Your task has been created.",
        ),
    ]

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

    result = asyncio.run(
        ai_service.generate_ai_response_async(
            message="Add a description to it.",
            conversation_history=conversation_history,
        )
    )

    assert result == (expected_response, [])

    mock_mcp_client.list_tools.assert_awaited_once()

    mock_openai_client.chat.completions.create.assert_awaited_once_with(
        model=ai_service.settings.openai_model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are LifeFlow, a personal productivity assistant. "
                    "Use available tools when they help answer the user's request. "
                    "Use conversation history to understand references to "
                    "previously discussed tasks, notes, and calendar events. "
                    "Never claim an action succeeded unless the tool confirms it. "
                    "Never approve or execute destructive actions on the user's behalf."
                ),
            },
            {
                "role": "user",
                "content": "Create a task called Prepare LifeFlow demo.",
            },
            {
                "role": "assistant",
                "content": "Your task has been created.",
            },
            {
                "role": "user",
                "content": "Add a description to it.",
            },
        ],
        tools=[],
        tool_choice="auto",
    )


def test_generate_ai_response_async_executes_mcp_tool(monkeypatch):
    """Test MCP tool execution while preserving conversation history."""

    expected_response = "You have two pending tasks."

    conversation_history = [
        AIChatMessage(
            role="user",
            content="Show me my pending tasks.",
        ),
        AIChatMessage(
            role="assistant",
            content="You have two pending tasks.",
        ),
    ]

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

    tool_call_response = MagicMock()
    tool_call_response.choices[0].message = mock_assistant_message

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
        ai_service.generate_ai_response_async(
            message="What about now?",
            conversation_history=conversation_history,
        )
    )

    assert result == (expected_response, [])

    mock_mcp_client.list_tools.assert_awaited_once()

    mock_execute_tool.assert_awaited_once_with(
        mock_mcp_client,
        "get_tasks",
        {},
    )

    assert mock_openai_client.chat.completions.create.await_count == 2

    first_call = mock_openai_client.chat.completions.create.await_args_list[0]

    assert first_call.kwargs["messages"][1:3] == [
        {
            "role": "user",
            "content": "Show me my pending tasks.",
        },
        {
            "role": "assistant",
            "content": "You have two pending tasks.",
        },
    ]

    assert first_call.kwargs["messages"][-1] == {
        "role": "tool",
        "tool_call_id": "call_test_123",
        "content": '{"tasks": ["Task 1", "Task 2"]}',
    }


def test_generate_ai_response_async_handles_mcp_tool_failure(monkeypatch):
    """Test that an MCP tool failure does not terminate the conversation."""

    mock_tool_call = MagicMock()
    mock_tool_call.id = "call_failure_123"
    mock_tool_call.function.name = "get_tasks"
    mock_tool_call.function.arguments = "{}"

    mock_assistant_message = MagicMock()
    mock_assistant_message.tool_calls = [mock_tool_call]
    mock_assistant_message.model_dump.return_value = {
        "role": "assistant",
        "content": None,
        "tool_calls": [],
    }

    first_response = MagicMock()
    first_response.choices[0].message = mock_assistant_message

    final_response = MagicMock()
    final_response.choices[0].message.tool_calls = None
    final_response.choices[0].message.content = "I couldn't retrieve your tasks."

    mock_openai_client = MagicMock()
    mock_openai_client.chat.completions.create = AsyncMock(
        side_effect=[first_response, final_response]
    )

    mock_openai_context = MagicMock()
    mock_openai_context.__aenter__ = AsyncMock(return_value=mock_openai_client)
    mock_openai_context.__aexit__ = AsyncMock(return_value=None)

    mock_mcp_client = MagicMock()
    mock_mcp_client.list_tools = AsyncMock(return_value=MagicMock(tools=[]))

    mock_mcp_context = MagicMock()
    mock_mcp_context.__aenter__ = AsyncMock(return_value=mock_mcp_client)
    mock_mcp_context.__aexit__ = AsyncMock(return_value=None)

    mock_execute_tool = AsyncMock(side_effect=RuntimeError("Internal MCP error"))

    monkeypatch.setattr(
        ai_service, "get_async_openai_client", lambda: mock_openai_context
    )
    monkeypatch.setattr(ai_service, "create_mcp_client", lambda: mock_mcp_context)
    monkeypatch.setattr(ai_service, "convert_mcp_tools_to_openai", lambda tools: [])
    monkeypatch.setattr(ai_service, "execute_mcp_tool", mock_execute_tool)

    result = asyncio.run(ai_service.generate_ai_response_async("Show my tasks."))

    assert result == ("I couldn't retrieve your tasks.", [])
    assert mock_openai_client.chat.completions.create.await_count == 2

    second_call = mock_openai_client.chat.completions.create.await_args_list[1]
    assert second_call.kwargs["messages"][-1]["content"] == (
        "This action could not be completed. Please try again or rephrase your request."
    )


def test_generate_ai_response_async_handles_mcp_connection_failure(monkeypatch):
    """Test that MCP connection failures become controlled service errors."""

    from lifeflow.backend.services.ai_service import AIServiceError

    mock_openai_client = MagicMock()
    mock_openai_context = MagicMock()
    mock_openai_context.__aenter__ = AsyncMock(return_value=mock_openai_client)
    mock_openai_context.__aexit__ = AsyncMock(return_value=None)

    mock_mcp_client = MagicMock()
    mock_mcp_client.list_tools = AsyncMock(
        side_effect=ConnectionError("MCP server unavailable")
    )

    mock_mcp_context = MagicMock()
    mock_mcp_context.__aenter__ = AsyncMock(return_value=mock_mcp_client)
    mock_mcp_context.__aexit__ = AsyncMock(return_value=None)

    monkeypatch.setattr(
        ai_service, "get_async_openai_client", lambda: mock_openai_context
    )
    monkeypatch.setattr(ai_service, "create_mcp_client", lambda: mock_mcp_context)

    with pytest.raises(AIServiceError):
        asyncio.run(ai_service.generate_ai_response_async("Show my tasks."))


@pytest.mark.parametrize(
    ("message", "expected_prompt", "expected_resources"),
    [
        (
            "Plan my day",
            "daily_planning",
            ["lifeflow://tasks", "lifeflow://calendar/events"],
        ),
        (
            "Prioritize my tasks",
            "prioritize_tasks",
            ["lifeflow://tasks"],
        ),
        (
            "Help me prepare for a meeting",
            "meeting_preparation",
            ["lifeflow://calendar/events", "lifeflow://notes"],
        ),
    ],
)
def test_get_productivity_context(
    monkeypatch,
    message,
    expected_prompt,
    expected_resources,
):
    """Test retrieving the appropriate MCP prompt and resources."""

    mock_client = MagicMock()

    mock_get_prompt = AsyncMock(return_value="Productivity prompt")
    mock_read_resource = AsyncMock(side_effect=lambda client, uri: f"Data from {uri}")

    monkeypatch.setattr(ai_service, "get_mcp_prompt", mock_get_prompt)
    monkeypatch.setattr(ai_service, "read_mcp_resource", mock_read_resource)

    result = asyncio.run(ai_service.get_productivity_context(mock_client, message))

    context, resources_used = result

    assert "Productivity prompt" in context

    mock_get_prompt.assert_awaited_once()
    assert mock_get_prompt.await_args.args[1] == expected_prompt

    actual_resources = [call.args[1] for call in mock_read_resource.await_args_list]
    assert actual_resources == expected_resources

    expected_resource_names = {
        "Plan my day": ["Tasks", "Calendar"],
        "Prioritize my tasks": ["Tasks"],
        "Help me prepare for a meeting": ["Calendar", "Notes"],
    }

    assert resources_used == expected_resource_names[message]


def test_get_productivity_context_for_ordinary_message(monkeypatch):
    """Test that ordinary conversations do not retrieve MCP context."""

    mock_get_prompt = AsyncMock()
    mock_read_resource = AsyncMock()

    monkeypatch.setattr(ai_service, "get_mcp_prompt", mock_get_prompt)
    monkeypatch.setattr(ai_service, "read_mcp_resource", mock_read_resource)

    result = asyncio.run(
        ai_service.get_productivity_context(
            MagicMock(),
            "Hello, how are you?",
        )
    )

    assert result == ("", [])
    mock_get_prompt.assert_not_awaited()
    mock_read_resource.assert_not_awaited()


def test_get_productivity_context_handles_failure(monkeypatch):
    """Test graceful handling when MCP context retrieval fails."""

    monkeypatch.setattr(
        ai_service,
        "get_mcp_prompt",
        AsyncMock(side_effect=RuntimeError("MCP unavailable")),
    )

    result = asyncio.run(
        ai_service.get_productivity_context(
            MagicMock(),
            "Plan my day",
        )
    )

    assert result == ("", [])
