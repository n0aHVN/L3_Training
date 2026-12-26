import json
from pathlib import Path

from demo_design import demo
from service import Service
from tools import BY_NAME, TOOLSETS, is_write

HERE = Path(__file__).parent


def test_only_the_tools_a_task_needs():
    assert not [n for n in TOOLSETS["read"] if is_write(n)]
    assert "issue_delete" not in {n for names in TOOLSETS.values() for n in names}


def test_pages_do_not_overlap_and_use_readable_ids():
    result = demo()
    one, two = ([i["id"] for i in result[p]["issues"]] for p in ("page_1", "page_2"))
    assert len(one) == 3 and not set(one) & set(two)
    assert result["page_1"]["next_cursor"] == one[-1] and all(i.startswith("BUG-") for i in one + two)


def test_long_text_is_cut_and_says_how_much():
    issue = demo()["long_issue"]
    assert "more characters]" in issue["description"] and len(issue["description"]) < 650
    assert issue["comments_total"] == 4 and len(issue["latest_comments"]) == 3


def test_a_retried_write_happens_once():
    result = demo()
    assert result["same_write_retried"]["replayed"]
    assert "already used" in result["same_key_other_text"]
    assert result["comments_after"].count("Safari is affected too.") == 1
    assert result == json.loads((HERE / "runs" / "design.json").read_text(encoding="utf-8"))


def test_every_write_tool_refuses_a_call_without_a_key():
    examples = {"issue_create": {"title": "t", "description": "d", "severity": "S3", "component": "web/cart"},
                "issue_comment": {"id": "BUG-101", "body": "b"}, "issue_set_status": {"id": "BUG-101", "status": "resolved"},
                "issue_delete": {"id": "BUG-101"}}
    assert set(examples) == {n for n in BY_NAME if is_write(n)}
    for name, args in examples.items():
        content, is_error = Service().call(name, args, {"issues:write", "issues:delete"})
        assert is_error and "idempotency_key" in content
