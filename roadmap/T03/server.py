"""The same MCP server with write tools and its own permission check.

    MOCK_API_TOKEN   the credential of the pretend mail and calendar backend. Required. Never sent to the client.
    MOCK_SCOPES      what this connection may do. Default: mail:read calendar:read
The server refuses a call without the scope, whatever the host or the model decided. It lists every tool on purpose,
so that a refusal can be shown; a real server would also hide the ones the connection may not use.
"""
import asyncio
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp import types  # noqa: E402
from mcp.server.lowlevel import Server  # noqa: E402
from mcp.server.stdio import stdio_server  # noqa: E402

import tools  # noqa: E402
import write_tools  # noqa: E402
from store import EVENTS  # noqa: E402

SCOPE_OF = {"search_emails": "mail:read", "get_email": "mail:read", "list_events": "calendar:read",
            **{t["name"]: t["scope"] for t in write_tools.WRITE_TOOLS}}


def build(token: str, scopes: set) -> Server:
    if not token:
        raise SystemExit("MOCK_API_TOKEN is not set")
    events = [dict(e) for e in EVENTS]

    async def list_tools(ctx, params):
        return types.ListToolsResult(tools=[
            types.Tool(name=t["name"], description=t["description"], input_schema=t["input_schema"])
            for t in [*tools.TOOLS, *write_tools.WRITE_TOOLS]])

    async def call_tool(ctx, params):
        name, args = params.name, params.arguments or {}
        if name not in SCOPE_OF:
            content, is_error = f"Unknown tool {name}.", True
        elif SCOPE_OF[name] not in scopes:
            content, is_error = f"Refused by the server: {name} needs the scope {SCOPE_OF[name]}. Do not retry.", True
        elif name in write_tools.BY_NAME:
            content, is_error = write_tools.run(name, args, events)
        else:
            content, is_error = tools.run(name, args)
        print(f"audit server tool={name} is_error={is_error}", file=sys.stderr)  # no arguments, no token
        return types.CallToolResult(content=[types.TextContent(type="text", text=content)], is_error=is_error)

    return Server("mock-mail", version="1.1.0", on_list_tools=list_tools, on_call_tool=call_tool)


async def main() -> None:
    server = build(os.environ.get("MOCK_API_TOKEN", ""),
                   set(os.environ.get("MOCK_SCOPES", "mail:read calendar:read").split()))
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
