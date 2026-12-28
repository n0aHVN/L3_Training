"""Plan mode cannot write, execute mode writes only approved source files. No model, no key."""
import pytest

from runtime import CONFIG, PROJECT, ask_person, make_run_tool, tools_for

NEW = {"path": "total.py", "content": "x"}


def test_the_default_is_read_only():
    assert [t["name"] for t in tools_for(CONFIG["default_mode"])] == ["list_files", "read_file"]


def test_plan_mode_refuses_a_write_even_if_the_model_asks():
    files = dict(PROJECT)
    with pytest.raises(PermissionError):
        make_run_tool("plan", files, lambda *a: True)("write_file", NEW)
    assert files == PROJECT


def test_execute_mode_needs_approval_and_never_touches_tests():
    files = dict(PROJECT)
    with pytest.raises(PermissionError, match="approve"):
        make_run_tool("execute", files, lambda *a: False)("write_file", NEW)
    with pytest.raises(PermissionError, match="never tests"):
        make_run_tool("execute", files, lambda *a: True)("write_file", {"path": "test_total.py", "content": "x"})
    assert files == PROJECT


def test_every_tool_has_a_reason():
    used = {n for m in CONFIG["modes"].values() for n in m["tools"]}
    assert used == set(CONFIG["tools"]) and all(t["why"] for t in CONFIG["tools"].values())


def test_execute_has_only_the_two_tools_it_needs():
    assert [t["name"] for t in tools_for("execute")] == ["read_file", "write_file"]
    with pytest.raises(PermissionError):
        make_run_tool("execute", dict(PROJECT), lambda *a: True)("list_files", {})


def test_with_nobody_to_ask_the_answer_is_no(monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    events = []
    assert ask_person("Cho ghi?", False, events) is False and events[0]["by"] == "nobody to ask"


def test_a_person_at_the_terminal_decides(monkeypatch):
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda prompt: "n")
    events = []
    assert ask_person("Cho ghi?", False, events, path="total.py") is False
    assert events[0]["by"] == "person at the terminal"
