"""The saved requests and what the API answered."""
import json
from pathlib import Path

import live_strict
from tools import TOOLSETS, validate

HERE = Path(__file__).parent


def saved(name: str) -> dict:
    return json.loads((HERE / "runs" / f"{name}.json").read_text(encoding="utf-8"))


def test_the_requests_that_work_use_auto_or_none_with_strict_tools():
    for name in live_strict.MUST_SUCCEED:
        body = saved(name)["request"]
        assert body == live_strict.requests()[name]
        assert body["tool_choice"]["type"] in ("auto", "none")
        assert [t["strict"] for t in body["tools"]] == [True] * len(TOOLSETS["triage"])


def test_forced_tool_choice_is_rejected_by_this_model():
    for name in ("forced_tool", "forced_any"):
        response = saved(name)["response"]
        assert response["http_status"] == 400 and "not supported for this model" in response["error"]["message"]


def test_strict_reaches_the_model_api():
    response = saved("strict_probe")["response"]
    assert response["http_status"] == 400 and "maximum, minimum are not supported" in response["error"]["message"]


def test_auto_called_a_tool_with_arguments_that_pass_the_schema():
    response = saved("auto_strict")["response"]
    calls = [b for b in response["content"] if b["type"] == "tool_use"]
    assert response["stop_reason"] == "tool_use" and calls
    assert all(validate(c["name"], c["input"]) == [] for c in calls)


def test_none_calls_no_tool():
    response = saved("none")["response"]
    assert not [b for b in response["content"] if b["type"] == "tool_use"]
