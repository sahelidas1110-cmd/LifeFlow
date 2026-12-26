"""MCP client integration for LifeFlow."""

from langsmith import traceable
from mcp import Client

from lifeflow.backend.core.config import settings


def get_mcp_server_url() -> str:
    """Return the configured MCP server URL."""

    return settings.mcp_server_url


def create_mcp_client() -> Client:
    """Create an MCP client for the LifeFlow MCP server."""

    return Client(get_mcp_server_url())


def convert_mcp_tools_to_openai(mcp_tools: list) -> list[dict]:
    """Convert MCP tool definitions into OpenAI function tools."""

    openai_tools = []

    for tool in mcp_tools:
        if tool.name.startswith(("confirm_", "execute_")):
            continue

        openai_tools.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.input_schema,
                },
            }
        )

    return openai_tools


@traceable(
    name="MCP Tool Execution",
    run_type="tool",
)
async def execute_mcp_tool(
    client: Client,
    tool_name: str,
    arguments: dict,
) -> str:
    """Execute an allowed MCP tool and return its result."""

    if tool_name.startswith(("confirm_", "execute_")):
        raise PermissionError(f"AI execution is not permitted for tool: {tool_name}")

    result = await client.call_tool(
        tool_name,
        arguments=arguments,
    )

    if result.is_error:
        raise RuntimeError(f"MCP tool execution failed: {tool_name}")

    if result.structured_content is not None:
        return str(result.structured_content)

    return "\n".join(
        content.text for content in result.content if hasattr(content, "text")
    )


async def read_mcp_resource(
    client: Client,
    resource_uri: str,
) -> str:
    """Read an MCP resource and return its text content."""

    result = await client.read_resource(resource_uri)

    return "\n".join(
        content.text for content in result.contents if hasattr(content, "text")
    )


async def get_mcp_prompt(
    client: Client,
    prompt_name: str,
    arguments: dict,
) -> str:
    """Retrieve an MCP prompt and return its text content."""

    result = await client.get_prompt(
        prompt_name,
        arguments=arguments,
    )

    return "\n".join(
        message.content.text
        for message in result.messages
        if hasattr(message.content, "text")
    )
