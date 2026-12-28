"""Old turns are dropped, the notes and the newest result stay. No model, no key."""
import json

from context_run import ROOT, TASK, compact


def exchange(n):
    return [{"role": "assistant", "content": [{"type": "tool_use", "id": str(n)}]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": str(n), "content": f"log {n}"}]}]


def test_only_the_notes_and_the_newest_exchange_are_sent():
    messages = [{"role": "user", "content": TASK}, *exchange(1), *exchange(2)]
    sent = compact(["auth.log: ok"])(messages)
    assert "auth.log: ok" in sent[0]["content"] and sent[0]["content"].startswith(TASK)
    assert sent[1:] == messages[-2:]
    assert len(messages) == 5  # the full history is not touched


def test_the_saved_report_shows_a_smaller_context_and_the_same_answer():
    report = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert report["before"]["correct"] and report["after"]["correct"]
    assert report["after"]["largest_context"] < report["before"]["largest_context"]
    assert (ROOT / "runs" / "after.notes.md").read_text(encoding="utf-8").strip()
