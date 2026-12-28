"""The classifier on scripted runs and the saved traces. No model, no key."""
import json

from tracing import CASES, ROOT, classify, holds, traced_run


def scripted(*replies):
    script = iter(replies)
    return lambda body, timeout: next(script)


def reply(reason, *content):
    return {"stop_reason": reason, "content": list(content), "usage": {"input_tokens": 5, "output_tokens": 1}}


def use(name, **args):
    return {"type": "tool_use", "id": "t", "name": name, "input": args}


def test_every_span_has_the_same_trace_id_and_the_fields():
    spans = traced_run(scripted(reply("tool_use", use("read_file", path="build.log")), reply("end_turn")), "x")
    assert len({s["trace_id"] for s in spans}) == 1
    model, tool = spans[0], spans[1]
    assert {"model", "stop_reason", "input_tokens", "latency_ms", "prompt_version"} <= set(model)
    assert {"tool", "args", "result_chars", "latency_ms", "error"} <= set(tool)


def test_failures_are_tagged():
    again = reply("tool_use", use("build_status"))
    assert "loop_no_progress" in classify(traced_run(scripted(again, again, again, reply("end_turn")), "x"))
    spans = traced_run(scripted(reply("tool_use", use("delete_file", path="build.log")), reply("end_turn")), "x")
    assert classify(spans) == {"permission_denial"}


def test_every_failure_class_seen_has_a_case_that_passes():
    saved = {c["id"]: [json.loads(line) for line in
                       (ROOT / "traces" / f"{c['id']}.jsonl").read_text(encoding="utf-8").splitlines()] for c in CASES}
    seen = set().union(*(classify(s) for s in saved.values()))
    assert seen <= {c["expect"] for c in CASES}
    assert all(holds(c, saved[c["id"]]) for c in CASES)
