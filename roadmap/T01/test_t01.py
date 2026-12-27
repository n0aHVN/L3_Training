import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import eval_selection  # noqa: E402
import log_calls  # noqa: E402
import tools  # noqa: E402


def test_three_tools_with_closed_schemas_and_descriptions():
    assert 2 <= len(tools.TOOLS) <= 3
    for tool in tools.TOOLS:
        assert len(tool["description"]) > 40
        assert tool["input_schema"]["additionalProperties"] is False


@pytest.mark.parametrize("name, args, reason", [
    ("list_events", {"date": "28/12"}, "does not match"),
    ("search_emails", {"query": "Lan", "limit": 500}, "maximum"),
    ("search_emails", {}, "required"),
    ("get_email", {"id": "gmail:a1", "extra": 1}, "Additional properties"),
    ("get_email", {"id": "gmail:zz9"}, "search_emails"),
    ("delete_email", {}, "unknown tool"),
])
def test_errors_are_flagged_and_say_why(name, args, reason):
    content, is_error = tools.run(name, args)
    assert is_error and reason in content


def test_a_good_call_returns_data():
    content, is_error = tools.run("list_events", {"date": "2026-12-28"})
    assert not is_error and [e["id"] for e in json.loads(content)["events"]] == ["calendar:e1", "calendar:e3"]


def test_the_direct_log_is_current():
    assert json.loads((ROOT / "runs" / "direct.json").read_text(encoding="utf-8")) == log_calls.direct()


def test_the_model_logs_show_a_success_and_a_recovered_error():
    success = json.loads((ROOT / "runs" / "model-success.json").read_text(encoding="utf-8"))
    error = json.loads((ROOT / "runs" / "model-error.json").read_text(encoding="utf-8"))
    assert success["answer"] and not any(s["tool_result"]["is_error"] for s in success["steps"])
    assert error["steps"][0]["tool_result"]["is_error"]
    assert any(not s["tool_result"]["is_error"] for s in error["steps"][1:])


def test_saved_scores_match_the_saved_replies():
    saved = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert eval_selection.score() == saved and saved["met"]
