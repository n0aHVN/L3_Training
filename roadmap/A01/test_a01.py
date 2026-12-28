"""The limits and every stop reason, with a scripted model: no key, no cost."""
import itertools

import pytest

from agent import run_agent

ASK = [{"type": "tool_use", "id": "t1", "name": "read_file", "input": {"path": "a"}}]


def reply(reason, content=(), tokens=10):
    return {"stop_reason": reason, "content": list(content), "usage": {"input_tokens": tokens, "output_tokens": 0}}


def run(replies, tool=lambda name, args: "ok", **limits):
    sent, script = [], iter(replies)

    def call(body, timeout):
        sent.append(list(body["messages"]))
        return next(script)

    return run_agent(call, "m", "task", [], tool, **limits), sent


@pytest.mark.parametrize("reason,status", [
    ("end_turn", "model_done"), ("max_tokens", "output_truncated"), ("refusal", "refused_needs_human"),
    ("stop_sequence", "stop_sequence_hit"), ("something_new", "unhandled_stop_reason:something_new")])
def test_each_final_stop_reason_has_its_own_status(reason, status):
    result, sent = run([reply(reason)])
    assert result["status"] == status and len(sent) == 1


def test_tool_use_appends_the_result_and_continues():
    result, sent = run([reply("tool_use", ASK), reply("end_turn")])
    assert result["status"] == "model_done"
    assert sent[1][-1]["content"][0] == {"type": "tool_result", "tool_use_id": "t1", "content": "ok",
                                         "is_error": False}


def test_pause_turn_sends_the_reply_back():
    result, sent = run([reply("pause_turn", [{"type": "text", "text": "..."}]), reply("end_turn")])
    assert result["status"] == "model_done" and sent[1][-1]["role"] == "assistant"


def test_a_tool_error_goes_back_to_the_model():
    def broken(name, args):
        raise ValueError("no such file")

    _, sent = run([reply("tool_use", ASK), reply("end_turn")], tool=broken)
    assert sent[1][-1]["content"][0]["is_error"] is True


def test_turn_limit():
    result, sent = run([reply("tool_use", ASK)] * 9, max_turns=3)
    assert result["status"] == "max_turns_reached" and result["turns"] == 3 and len(sent) == 3


def test_token_budget():
    result, sent = run([reply("tool_use", ASK, tokens=60)] * 9, token_budget=100)
    assert result["status"] == "token_budget_exhausted" and len(sent) == 2


def test_deadline():
    ticks = itertools.count(step=4)  # each look at the clock is four seconds later
    result, sent = run([reply("tool_use", ASK)] * 9, deadline_s=10, clock=lambda: next(ticks))
    assert result["status"] == "deadline_exceeded" and len(sent) == 2


def test_a_failed_call_is_reported():
    def call(body, timeout):
        raise TimeoutError("timed out")

    result = run_agent(call, "m", "task", [], None)
    assert result["status"] == "api_error" and "timed out" in result["text"]


def test_a_call_cut_off_by_the_time_limit():
    ticks = itertools.count(step=6)

    def call(body, timeout):
        raise TimeoutError("timed out")

    result = run_agent(call, "m", "task", [], None, deadline_s=10, clock=lambda: next(ticks))
    assert result["status"] == "deadline_exceeded"


def test_done_only_when_the_check_passes():
    result, sent = run([reply("end_turn")], check=lambda: None)
    assert result["status"] == "verified_done" and len(sent) == 1


def test_a_failed_check_goes_back_to_the_model():
    problems = iter(["test fail", None])
    result, sent = run([reply("end_turn"), reply("end_turn")], check=lambda: next(problems))
    assert result["status"] == "verified_done" and result["turns"] == 2
    assert "test fail" in sent[1][-1]["content"]


def test_a_check_that_never_passes_hits_the_turn_limit():
    result, _ = run([reply("end_turn")] * 9, check=lambda: "test fail", max_turns=3)
    assert result["status"] == "max_turns_reached"


def test_the_gate_runs_the_failing_test():
    from run import FILES, run_test

    assert "3 == 6" in run_test(FILES)
    assert run_test({"total.py": "def total(items):\n    return sum(items)\n"}) is None
