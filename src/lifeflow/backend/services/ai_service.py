"""AI Assistant business logic."""

import json

from langsmith import traceable

from lifeflow.backend.core.config import settings
from lifeflow.backend.integrations.mcp.client import (
    convert_mcp_tools_to_openai,
    create_mcp_client,
    execute_mcp_tool,
)
from lifeflow.backend.integrations.openai.client import (
    get_async_openai_client,
    get_openai_client,
)
from lifeflow.backend.schemas.ai import AIChatMessage


def generate_ai_response(message: str) -> str:
    """Generate an AI response to the user's message."""

    client = get_openai_client()

    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {
                "role": "user",
                "content": message,
            }
        ],
    )

    return response.choices[0].message.content or ""


@traceable(
    name="LifeFlow AI Assistant",
    run_type="chain",
)
async def generate_ai_response_async(
    message: str,
    conversation_history: list[AIChatMessage] | None = None,
) -> str:
    """Generate an AI response using MCP tools and conversation history."""

    messages = [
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
        }
    ]

    if conversation_history:
        messages.extend(
            previous_message.model_dump() for previous_message in conversation_history
        )

    messages.append(
        {
            "role": "user",
            "content": message,
        }
    )

    async with get_async_openai_client() as openai_client:
        async with create_mcp_client() as mcp_client:
            mcp_tool_result = await mcp_client.list_tools()

            available_tools = convert_mcp_tools_to_openai(mcp_tool_result.tools)

            for _ in range(5):
                response = await openai_client.chat.completions.create(
                    model=settings.openai_model,
                    messages=messages,
                    tools=available_tools,
                    tool_choice="auto",
                )

                assistant_message = response.choices[0].message

                if not assistant_message.tool_calls:
                    return assistant_message.content or ""

                messages.append(assistant_message.model_dump(exclude_none=True))

                for tool_call in assistant_message.tool_calls:
                    tool_name = tool_call.function.name
                    arguments = json.loads(tool_call.function.arguments)

                    tool_result = await execute_mcp_tool(
                        mcp_client,
                        tool_name,
                        arguments,
                    )

                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": tool_result,
                        }
                    )

    return "I couldn't complete the request within the allowed tool-call limit."
