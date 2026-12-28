"""State survives a cut-off and a step counts as done only when the file shows it. No model, no key."""
import json

import pytest

from plan_agent import PROJECT, Interrupted, Workspace, resume_task


@pytest.fixture
def space(tmp_path):
    for name, content in PROJECT.items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    return Workspace(tmp_path, stop_after=1)


def test_interrupt_keeps_the_saved_progress(space):
    space.run_tool("save_plan", {"files": list(PROJECT)})
    space.run_tool("write_file", {"path": "cart.py", "content": "from math_utils import total\n"})
    with pytest.raises(Interrupted):
        space.run_tool("finish_step", {"file": "cart.py"})
    again = Workspace(space.work).state()
    assert [s["status"] for s in again["steps"] if s["file"] == "cart.py"] == ["done"]
    assert "cart.py" in resume_task(again)


def test_a_step_is_not_done_while_the_old_name_is_there(space):
    space.run_tool("save_plan", {"files": list(PROJECT)})
    with pytest.raises(ValueError, match="still contains"):
        space.run_tool("finish_step", {"file": "cart.py"})


def test_the_saved_runs_show_a_resume():
    from plan_agent import ROOT
    first = json.loads((ROOT / "runs" / "run1-interrupted.state.json").read_text(encoding="utf-8"))
    second = json.loads((ROOT / "runs" / "run2-resumed.state.json").read_text(encoding="utf-8"))
    done_first = {s["file"] for s in first["steps"] if s["status"] == "done"}
    assert len(done_first) == 2 and all(s["status"] == "done" for s in second["steps"])
    events = (ROOT / "runs" / "run2-resumed.jsonl").read_text(encoding="utf-8").splitlines()
    written = {e["input"]["path"] for e in map(json.loads, events) if e.get("name") == "write_file"}
    assert not written & done_first  # finished files are not written again
