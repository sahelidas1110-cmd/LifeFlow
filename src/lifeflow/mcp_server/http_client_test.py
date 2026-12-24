import asyncio

from mcp import Client


async def main():
    server_url = "http://127.0.0.1:8001/mcp"

    async with Client(server_url) as client:
        print("\nConnected to LifeFlow MCP Server!")

        tools = await client.list_tools()
        resources = await client.list_resources()
        prompts = await client.list_prompts()

        print(f"\nTools discovered: {len(tools.tools)}")
        for tool in tools.tools:
            print(f"- {tool.name}")

        print(f"\nResources discovered: {len(resources.resources)}")
        for resource in resources.resources:
            print(f"- {resource.uri}")

        print(f"\nPrompts discovered: {len(prompts.prompts)}")
        for prompt in prompts.prompts:
            print(f"- {prompt.name}")

        print("\nTesting MCP tool execution...")

        result = await client.call_tool(
            "get_server_status",
            arguments={},
        )

        print("\nServer status result:")
        print(result)

        print("\nTesting MCP resource reading...")

        resource_result = await client.read_resource("lifeflow://tasks")

        print("\nTasks resource result:")
        for content in resource_result.contents:
            print(content.text)

        print("\nTesting MCP prompt retrieval...")

        prompt_result = await client.get_prompt(
            "daily_planning",
            arguments={
                "planning_date": "2026-12-24",
                "focus": "finish LifeFlow development",
            },
        )

        print("\nDaily planning prompt result:")
        for message in prompt_result.messages:
            print(message.content.text)


if __name__ == "__main__":
    asyncio.run(main())
