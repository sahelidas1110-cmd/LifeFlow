"""Test the LifeFlow MCP server using an in-memory client."""

import asyncio

from mcp import Client

from lifeflow.mcp_server.server import mcp_server


async def main() -> None:
    """Connect to the MCP server and discover available tools."""

    async with Client(mcp_server) as client:
        result = await client.list_tools()

        print("Available MCP tools:")

        for tool in result.tools:
            print(f"- {tool.name}: {tool.description}")

        # result = await client.call_tool("get_server_status")

        # print("\nTool execution result:")
        # print(result)

        tasks_result = await client.call_tool("get_tasks")

        print("\nTasks retrieved from LifeFlow:")
        print(tasks_result)

        notes_result = await client.call_tool("get_notes")

        print("\nNotes retrieved from LifeFlow:")
        print(notes_result)

        # note_result = await client.call_tool(
        #     "create_note",
        #     arguments={
        #         "title": "MCP Integration Test",
        #         "content": "Testing note creation through the LifeFlow MCP server.",
        #         "category": "Testing",
        #     },
        # )

        # print("\nNote creation result:")
        # print(note_result)

        # created_note = note_result.structured_content

        # update_result = await client.call_tool(
        #     "update_note",
        #     arguments={
        #         "note_id": created_note["id"],
        #         "title": "MCP Integration Test - Updated",
        #         "category": "Development",
        #     },
        # )

        # print("\nNote update result:")
        # print(update_result)

        # search_result = await client.call_tool(
        #     "search_notes",
        #     arguments={
        #         "query": "MCP Integration Test",
        #     },
        # )

        # print("\nNote search result:")
        # print(search_result)

        # deletion_request = await client.call_tool(
        #     "request_note_deletion",
        #     arguments={
        #         "note_id": created_note["id"],
        #     },
        # )

        # print("\nNote deletion request:")
        # print(deletion_request)

        # action_id = deletion_request.structured_content["action_id"]

        # approval_result = await client.call_tool(
        #     "confirm_note_deletion",
        #     arguments={
        #         "action_id": action_id,
        #         "decision": "approved",
        #     },
        # )

        # print("\nNote deletion approval:")
        # print(approval_result)

        # execution_result = await client.call_tool(
        #     "execute_note_deletion",
        #     arguments={
        #         "action_id": action_id,
        #     },
        # )

        # print("\nNote deletion execution:")
        # print(execution_result)

        # verification_result = await client.call_tool(
        #     "get_notes",
        #     arguments={
        #         "skip": 0,
        #         "limit": 20,
        #     },
        # )

        # print("\nNotes after deletion:")
        # print(verification_result)

        # update_result = await client.call_tool(
        #     "update_task",
        #     arguments={
        #         "task_id": 1,
        #         "priority": "medium",
        #     },
        # )

        # print("\nTask update result:")
        # print(update_result)

        # deletion_result = await client.call_tool(
        #     "request_task_deletion",
        #     arguments={
        #         "task_id": 2,
        #     },
        # )

        # action_id = deletion_result.structured_content["action_id"]

        # confirmation_result = await client.call_tool(
        #     "confirm_task_deletion",
        #     arguments={
        #         "action_id": action_id,
        #         "decision": "rejected",
        #     },
        # )

        # print("\nTask deletion rejection result:")
        # print(confirmation_result)

        # print("\nTask deletion confirmation request:")
        # print(deletion_result)

        # test_task_result = await client.call_tool(
        #     "create_task",
        #     arguments={
        #         "title": "Temporary MCP deletion test",
        #         "description": (
        #             "Created specifically to test confirmation-based deletion."
        #         ),
        #         "priority": "low",
        #         "status": "pending",
        #     },
        # )

        # test_task = json.loads(test_task_result.content[0].text)

        # print("\nTemporary test task created:")
        # print(test_task)

        # deletion_result = await client.call_tool(
        #     "request_task_deletion",
        #     arguments={
        #         "task_id": test_task["id"],
        #     },
        # )

        # deletion_confirmation = deletion_result.structured_content

        # print("\nDeletion confirmation requested:")
        # print(deletion_confirmation)

        # approval_result = await client.call_tool(
        #     "confirm_task_deletion",
        #     arguments={
        #         "action_id": deletion_confirmation["action_id"],
        #         "decision": "approved",
        #     },
        # )

        # print("\nTask deletion approval result:")
        # print(approval_result)

        # execution_result = await client.call_tool(
        #     "execute_task_deletion",
        #     arguments={
        #         "action_id": "4e169f57-1e3d-4400-9ac7-16423a7b6e9d",
        #     },
        # )

        # print("\nTask deletion execution result:")
        # print(execution_result)


if __name__ == "__main__":
    asyncio.run(main())
