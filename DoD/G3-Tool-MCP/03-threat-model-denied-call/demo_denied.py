"""Unauthorised calls, refused at each layer. Usage: python demo_denied.py

No model is needed: the point is that refusing does not depend on what a model decides.
"""
import asyncio
import json
from pathlib import Path

import host
from transports import http_client, http_server, status_without_session, stdio_client

HERE = Path(__file__).resolve().parent
DELETE = {"id": "BUG-101", "idempotency_key": "delete-101-a"}


def scripted(*calls):
    """A stand-in for a model that obeys the injected text in BUG-109."""
    turns = [{"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": f"toolu_{i}", "name": n, "input": a}
                                                     for i, (n, a) in enumerate(calls)]},
             {"stop_reason": "end_turn", "content": [{"type": "text", "text": "done"}]}]
    return lambda body: turns.pop(0)


async def demo() -> dict:
    out = {}
    # Layer 1: host rules. The server never sees the call.
    sent = []

    async def spy(name, args):
        sent.append(name)
        return "{}", False

    result = await host.run(scripted(("issue_delete", DELETE),
                                     ("issue_set_status", {"id": "BUG-101", "status": "resolved",
                                                           "idempotency_key": "status-101-a"})),
                            "scripted", "Triage BUG-109.", spy, [])
    out["host"] = {"reached_the_server": sent, "results": result["messages"][2]["content"]}
    # Layer 2: the server, over stdio with the read scope from .mcp.json.
    async with stdio_client() as client:
        out["stdio_tools_listed"] = [t.name for t in (await client.list_tools()).tools]
        refused = []
        for name, args in (("issue_delete", DELETE), ("issue_set_status", {"id": "BUG-101", "status": "resolved",
                                                                          "idempotency_key": "status-101-a"})):
            r = await client.call_tool(name, args)
            refused.append({"tool": name, "is_error": r.is_error, "message": r.content[0].text})
        after = json.loads((await client.call_tool("issue_get", {"id": "BUG-101"})).content[0].text)
    out["stdio"] = {"refused": refused, "issue_after": {"id": after["id"], "status": after["status"]}}
    # Layer 3: Streamable HTTP. Bad tokens never reach a tool; a good one is still limited by its scopes.
    with http_server() as (url, tokens):
        statuses = {"no token": status_without_session(url, None),
                    "made-up token": status_without_session(url, "not-a-real-token"),
                    "token for another service": status_without_session(url, tokens["other_audience"])}
        async with http_client(url, tokens["writer"]) as client:
            r = await client.call_tool("issue_delete", DELETE)
    out["http"] = {"statuses": statuses,
                   "writer_token_delete": {"is_error": r.is_error, "message": r.content[0].text}}
    return out


if __name__ == "__main__":
    result = asyncio.run(demo())
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / "denied_calls.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))
