"""The configured server over both transports. No model and no key."""
import asyncio
import json
from pathlib import Path

from transports import http_client, http_server, status_without_session, stdio_client

HERE = Path(__file__).parent


def test_the_configured_server_exposes_the_three_primitives():
    async def session():
        async with stdio_client() as client:
            tools = [t.name for t in (await client.list_tools()).tools]
            resources = (await client.list_resources()).resources
            read = await client.read_resource(resources[0].uri)
            prompts = [p.name for p in (await client.list_prompts()).prompts]
            prompt = await client.get_prompt("file_bug", {"report": "Export is empty."})
            return tools, read.contents[0].text, prompts, prompt.messages[0].content.text

    tools, resource, prompts, prompt = asyncio.run(session())
    assert tools == ["issue_search", "issue_get"]  # .mcp.json grants issues:read only
    assert "web/checkout" in resource and prompts == ["file_bug"] and "Export is empty." in prompt


def test_the_scopes_in_the_configuration_decide_which_tools_exist():
    async def listed():
        async with stdio_client("issues:read issues:write") as client:
            return [t.name for t in (await client.list_tools()).tools]

    assert "issue_create" in asyncio.run(listed())


def test_streamable_http_needs_a_token_for_this_server():
    with http_server() as (url, tokens):
        assert status_without_session(url, None) == 401
        assert status_without_session(url, tokens["other_audience"]) == 401

        async def search():
            async with http_client(url, tokens["reader"]) as client:
                return await client.call_tool("issue_search", {"limit": 1})

        result = asyncio.run(search())
    assert not result.is_error and "BUG-101" in result.content[0].text


def test_the_saved_stdio_trace_is_json_rpc_with_capability_negotiation():
    trace = [json.loads(x) for x in (HERE / "runs" / "stdio_jsonrpc.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all(next(iter(row.values()))["jsonrpc"] == "2.0" for row in trace)
    assert trace[0]["client"]["method"] == "initialize"
    assert {"tools", "resources", "prompts"} <= set(trace[1]["server"]["result"]["capabilities"])
    assert trace[-1]["server"]["result"]["isError"] is True
