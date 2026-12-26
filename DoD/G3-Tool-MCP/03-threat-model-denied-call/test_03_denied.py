import asyncio
import json
from pathlib import Path

import demo_denied
import host
from service import Service
from transports import http_client, http_server, stdio_client

HERE = Path(__file__).parent


def test_unauthorised_calls_are_refused_at_every_layer():
    result = asyncio.run(demo_denied.demo())
    assert result["host"]["reached_the_server"] == []
    assert all(r["is_error"] for r in result["host"]["results"])
    assert result["stdio_tools_listed"] == ["issue_search", "issue_get"]
    assert all(r["is_error"] and "Permission denied" in r["message"] for r in result["stdio"]["refused"])
    assert result["stdio"]["issue_after"]["status"] == "open"
    assert set(result["http"]["statuses"].values()) == {401}
    assert result["http"]["writer_token_delete"]["is_error"]
    assert result == json.loads((HERE / "runs" / "denied_calls.json").read_text(encoding="utf-8"))


def test_every_denial_is_audited():
    service = Service()
    service.call("issue_delete", {"id": "BUG-101", "idempotency_key": "delete-101-a"}, {"issues:read"}, "reader")
    assert service.audit == [{"client": "reader", "tool": "issue_delete", "outcome": "denied"}]
    assert "BUG-101" in service.store.issues


def test_no_token_appears_in_a_result_or_a_saved_trace():
    async def session():
        with http_server() as (url, tokens):
            async with http_client(url, tokens["reader"]) as client:
                r = await client.call_tool("issue_delete", {"id": "BUG-101", "idempotency_key": "delete-101-a"})
                return r.content[0].text, list(tokens.values())

    text, tokens = asyncio.run(session())
    saved = "".join(p.read_text(encoding="utf-8") for p in (HERE / "runs").glob("*"))
    assert not [t for t in tokens if t in text or t in saved]
    assert "Bearer " not in saved


def test_writes_need_approval():
    async def execute(name, args):
        return "{}", False

    call = {"id": "t1", "name": "issue_create", "input": {}}
    refused = asyncio.run(host.one_call(call, execute, lambda n, a: False, __import__("collections").Counter(), [], 0))
    approved = asyncio.run(host.one_call(call, execute, lambda n, a: True, __import__("collections").Counter(), [], 0))
    assert refused["is_error"] and "is_error" not in approved
