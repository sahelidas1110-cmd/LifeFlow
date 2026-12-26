"""AI Assistant business logic."""

import json
import logging
from datetime import date

from langsmith import traceable

from lifeflow.backend.core.config import settings
from lifeflow.backend.integrations.mcp.client import (
    convert_mcp_tools_to_openai,
    create_mcp_client,
    execute_mcp_tool,
    get_mcp_prompt,
    read_mcp_resource,
)
from lifeflow.backend.integrations.openai.client import (
    get_async_openai_client,
    get_openai_client,
)
from lifeflow.backend.schemas.ai import AIChatMessage

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Raised when the AI Assistant cannot complete a request."""


def generate_ai_response(message: str) -> str:
    """Generate an AI response to the user's message."""

    client = get_openai_client()

    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": message}],
    )

    return response.choices[0].message.content or ""


async def get_productivity_context(client, message: str) -> str:
    """Retrieve relevant MCP prompts and resources for productivity requests."""

    message_lower = message.lower()

    prompt_name = None
    prompt_arguments = {}
    resource_uris = []

    # Identify reusable productivity prompts.
    if any(
        phrase in message_lower
        for phrase in (
            "prepare for a meeting",
            "prepare for my meeting",
            "meeting preparation",
            "help me prepare",
        )
    ):
        prompt_name = "meeting_preparation"
        prompt_arguments = {
            "meeting_title": message,
            "preparation_goal": "prepare effectively for the meeting",
        }

    elif any(word in message_lower for word in ("prioritize", "prioritise")):
        prompt_name = "prioritize_tasks"
        prompt_arguments = {"planning_goal": message}

    elif any(phrase in message_lower for phrase in ("plan my day", "daily plan")):
        prompt_name = "daily_planning"
        prompt_arguments = {
            "planning_date": date.today().isoformat(),
            "focus": message,
        }

    # Identify resources independently of productivity prompts.
    task_keywords = (
        "task",
        "tasks",
        "to-do",
        "todo",
        "overdue",
        "pending work",
    )

    note_keywords = ("note", "notes")

    calendar_keywords = (
        "calendar",
        "meeting",
        "meetings",
        "event",
        "events",
        "schedule",
        "scheduled",
        "appointment",
        "appointments",
    )

    if any(word in message_lower for word in task_keywords):
        resource_uris.append("lifeflow://tasks")

    if any(word in message_lower for word in note_keywords):
        resource_uris.append("lifeflow://notes")

    if any(word in message_lower for word in calendar_keywords):
        resource_uris.append("lifeflow://calendar/events")

    # Productivity prompts also need their supporting resources.
    if prompt_name == "daily_planning":
        resource_uris.extend(
            [
                "lifeflow://tasks",
                "lifeflow://calendar/events",
            ]
        )

    elif prompt_name == "prioritize_tasks":
        resource_uris.append("lifeflow://tasks")

    elif prompt_name == "meeting_preparation":
        resource_uris.extend(
            [
                "lifeflow://calendar/events",
                "lifeflow://notes",
            ]
        )

    # Remove duplicate resource URIs while preserving order.
    resource_uris = list(dict.fromkeys(resource_uris))

    if not prompt_name and not resource_uris:
        return "", []

    context_parts = []
    resources_used = []

    # Retrieve the selected MCP prompt, if applicable.
    if prompt_name:
        try:
            prompt = await get_mcp_prompt(
                client,
                prompt_name,
                prompt_arguments,
            )
            context_parts.append(f"Relevant productivity instructions:\n{prompt}")
        except Exception:
            logger.exception("Unable to retrieve MCP productivity prompt.")

    # Retrieve relevant read-only MCP resources.
    resource_names = {
        "lifeflow://tasks": "Tasks",
        "lifeflow://notes": "Notes",
        "lifeflow://calendar/events": "Calendar",
    }

    for uri in resource_uris:
        try:
            content = await read_mcp_resource(client, uri)

            context_parts.append(f"{uri}:\n{content}")
            resources_used.append(resource_names[uri])

        except Exception:
            logger.exception("Unable to retrieve MCP resource: %s", uri)

    if not context_parts:
        return "", []

    return "\n\n".join(context_parts), resources_used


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

    messages.append({"role": "user", "content": message})

    try:
        async with get_async_openai_client() as openai_client:
            async with create_mcp_client() as mcp_client:
                mcp_tool_result = await mcp_client.list_tools()
                available_tools = convert_mcp_tools_to_openai(mcp_tool_result.tools)
                productivity_context, resources_used = await get_productivity_context(
                    mcp_client,
                    message,
                )

                if productivity_context:
                    messages.append(
                        {
                            "role": "system",
                            "content": productivity_context,
                        }
                    )
                for _ in range(5):
                    response = await openai_client.chat.completions.create(
                        model=settings.openai_model,
                        messages=messages,
                        tools=available_tools,
                        tool_choice="auto",
                    )

                    assistant_message = response.choices[0].message

                    if not assistant_message.tool_calls:
                        return assistant_message.content or "", resources_used

                    messages.append(assistant_message.model_dump(exclude_none=True))

                    for tool_call in assistant_message.tool_calls:
                        try:
                            tool_name = tool_call.function.name
                            arguments = json.loads(tool_call.function.arguments)

                            tool_result = await execute_mcp_tool(
                                mcp_client,
                                tool_name,
                                arguments,
                            )
                        except Exception:
                            logger.exception("MCP tool execution failed.")
                            tool_result = (
                                "This action could not be completed. "
                                "Please try again or rephrase your request."
                            )

                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tool_call.id,
                                "content": tool_result,
                            }
                        )

        return (
            "I couldn't complete the request within the allowed tool-call limit.",
            resources_used,
        )

    except Exception as exc:
        logger.exception("AI Assistant request failed.")
        raise AIServiceError("The AI Assistant is temporarily unavailable.") from exc
