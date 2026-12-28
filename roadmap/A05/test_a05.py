"""The context budget, the memory rules and resuming. No model, no key."""
import json

import pytest

from context_run import CONTEXT_LIMIT, LOGS, ROOT, TASK, compact, resume_task
from memory import Memory


def exchange(n):
    return [{"role": "assistant", "content": [{"type": "tool_use", "id": str(n)}]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": str(n), "content": f"log {n}"}]}]


@pytest.fixture
def memory(tmp_path):
    return Memory(tmp_path, "test-user")


def test_nothing_is_dropped_below_75_percent(memory):
    messages = [{"role": "user", "content": TASK}, *exchange(1), *exchange(2)]
    assert compact(memory, [int(CONTEXT_LIMIT * 0.74)])(messages) == messages


def test_at_75_percent_old_results_are_dropped_for_good(memory):
    memory.save("auth.log", "ok", "auth.log", today="2026-01-01")
    sizes = [int(CONTEXT_LIMIT * 0.75)]
    trim = compact(memory, sizes)
    messages = [{"role": "user", "content": TASK}, *exchange(1), *exchange(2)]
    sent = trim(messages)
    assert "auth.log: ok" in sent[0]["content"] and sent[1:] == messages[-2:]
    assert len(messages) == 5  # the full history is not touched
    sizes.append(100)  # the next request is small again: the dropped turns do not come back
    later = trim([*messages, *exchange(3)])
    assert later[0] == sent[0] and later[1:] == [*exchange(2), *exchange(3)]


def test_saving_again_updates_instead_of_appending(memory):
    assert memory.save("cart.log", "ok", "cart.log", today="2026-01-01") == "saved"
    assert memory.save("cart.log", "lỗi", "cart.log", today="2026-01-02") == "updated"
    assert memory.load() == {"cart.log": {"note": "lỗi", "source": "cart.log", "date": "2026-01-02"}}
    assert memory.notes.read_text(encoding="utf-8").count("cart.log") == 2  # one line: key and source


@pytest.mark.parametrize("note", ["password=hunter2", "API_KEY: abc123", "Bearer abcdefghij", "sk-or-v1-0123456789"])
def test_a_credential_is_never_stored(memory, note):
    with pytest.raises(ValueError, match="credential"):
        memory.save("cart.log", note, "cart.log")
    assert memory.load() == {}


def test_memory_is_scoped_per_user(tmp_path):
    Memory(tmp_path, "user-a").save("cart.log", "ok", "cart.log")
    assert Memory(tmp_path, "user-b").load() == {}
    with pytest.raises(ValueError, match="user id"):
        Memory(tmp_path, "../user-a")


def test_resume_reads_only_what_memory_does_not_cover(memory):
    memory.save("auth.log", "ok", "auth.log")
    assert "Còn phải đọc: cart.log, payment.log, mail.log." in resume_task(memory)
    for name in LOGS:
        memory.save(name, "ok", name)
    assert "không đọc lại file nào" in resume_task(memory)


def test_the_saved_report_shows_the_budget_and_the_resume():
    report = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert report["before"]["correct"] and report["after"]["correct"] and report["resume"]["correct"]
    assert report["after"]["compactions"] and report["after"]["largest_context"] < report["before"]["largest_context"]
    assert report["cut"]["status"] == "max_turns_reached"
    assert not set(report["resume"]["files_read"]) & set(report["cut"]["files_read"][:report["cut"]["notes"]])
