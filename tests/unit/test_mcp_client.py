"""Unit tests for the MCP client integration."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from lifeflow.backend.integrations.mcp.client import (
    convert_mcp_tools_to_openai,
    execute_mcp_tool,
)


def test_convert_mcp_tools_to_openai_excludes_confirmation_tools():
    """Test that confirmation and execution tools are excluded."""

    mcp_tools = [
        SimpleNamespace(
            name="get_tasks",
            description="Retrieve tasks.",
            input_schema={"type": "object"},
        ),
        SimpleNamespace(
            name="request_task_deletion",
            description="Request task deletion.",
            input_schema={"type": "object"},
        ),
        SimpleNamespace(
            name="confirm_task_deletion",
            description="Confirm task deletion.",
            input_schema={"type": "object"},
        ),
        SimpleNamespace(
            name="execute_task_deletion",
            description="Execute task deletion.",
            input_schema={"type": "object"},
        ),
    ]

    result = convert_mcp_tools_to_openai(mcp_tools)

    tool_names = [tool["function"]["name"] for tool in result]

    assert tool_names == [
        "get_tasks",
        "request_task_deletion",
    ]


@pytest.mark.parametrize(
    "tool_name",
    [
        "confirm_task_deletion",
        "execute_task_deletion",
        "confirm_note_deletion",
        "execute_note_deletion",
        "confirm_calendar_event_deletion",
        "execute_calendar_event_deletion",
    ],
)
def test_execute_mcp_tool_rejects_destructive_confirmation_tools(tool_name):
    """Test that AI cannot approve or execute destructive actions."""

    mock_client = MagicMock()

    with pytest.raises(PermissionError):
        asyncio.run(
            execute_mcp_tool(
                client=mock_client,
                tool_name=tool_name,
                arguments={},
            )
        )

    mock_client.call_tool.assert_not_called()


def test_execute_mcp_tool_calls_allowed_tool():
    """Test that an allowed MCP tool executes successfully."""

    mock_client = MagicMock()

    mock_result = MagicMock()
    mock_result.is_error = False
    mock_result.structured_content = {"tasks": []}

    mock_client.call_tool = AsyncMock(return_value=mock_result)

    result = asyncio.run(
        execute_mcp_tool(
            client=mock_client,
            tool_name="get_tasks",
            arguments={},
        )
    )

    assert result == "{'tasks': []}"

    mock_client.call_tool.assert_awaited_once_with(
        "get_tasks",
        arguments={},
    )
