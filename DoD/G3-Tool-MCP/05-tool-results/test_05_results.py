import asyncio
import json
from pathlib import Path

import host
from service import Service

HERE = Path(__file__).parent
SCOPES = {"issues:read"}


def use(number, name="issue_get", **args):
    return {"type": "tool_use", "id": f"toolu_{number}", "name": name, "input": args}


def fake(*turns):
    bodies = []

    def client(body):
        bodies.append(body)
        calls = turns[len(bodies) - 1] if len(bodies) <= len(turns) else []
        content = calls or [{"type": "text", "text": "done"}]
        return {"content": content, "stop_reason": "tool_use" if calls else "end_turn"}

    client.bodies = bodies
    return client


def run(client, execute=None, **kwargs):
    service = Service()

    async def default(name, args):
        return service.call(name, args, SCOPES)

    return asyncio.run(host.run(client, "m", "task", execute or default, [], backoff=0, **kwargs))


def test_all_parallel_results_return_together_with_matching_ids():
    client = fake([{"type": "thinking", "thinking": "", "signature": "s"},
                   use(1, id="BUG-101"), use(2, id="BUG-104"), use(3, id="BUG-999")])
    result = run(client)
    assistant, user = result["messages"][1], result["messages"][2]
    assert assistant["content"][0]["type"] == "thinking"  # returned unchanged
    assert user["role"] == "user" and [b["type"] for b in user["content"]] == ["tool_result"] * 3
    assert [b["tool_use_id"] for b in user["content"]] == ["toolu_1", "toolu_2", "toolu_3"]
    assert [b.get("is_error", False) for b in user["content"]] == [False, False, True]
    assert "issue_search" in user["content"][2]["content"]
    assert client.bodies[1]["messages"] == result["messages"][:3]


def test_a_crash_that_is_transient_is_retried_then_reported():
    attempts = []

    async def down(name, args):
        attempts.append(name)
        raise TimeoutError("timed out")

    result = run(fake([use(1, id="BUG-101")]), execute=down)
    block = result["messages"][2]["content"][0]
    assert len(attempts) == 1 + host.MAX_TRANSIENT_RETRIES
    assert block["is_error"] and "unavailable" in block["content"]


def test_a_repeated_call_is_stopped_and_the_last_turn_cannot_call_tools():
    client = fake(*[[use(i, id="BUG-101")] for i in range(1, 6)])
    result = run(client, max_turns=4)
    outcomes = [c["outcome"] for c in result["calls"]]
    assert outcomes[:3] == ["ok", "ok", "repeated"]
    assert [b["tool_choice"]["type"] for b in client.bodies] == ["auto", "auto", "auto", "none"]


def test_the_real_run_followed_the_contract():
    saved = json.loads((HERE / "runs" / "parallel.json").read_text(encoding="utf-8"))
    messages = saved["messages"]
    first = [b for b in messages[1]["content"] if b["type"] == "tool_use"]
    results = messages[2]["content"]
    assert len(first) == 3 and messages[2]["role"] == "user"
    assert [r["tool_use_id"] for r in results] == [c["id"] for c in first]
    assert [bool(r.get("is_error")) for r in results] == [c["input"]["id"] == "BUG-999" for c in first]
    assert saved["answer"]
