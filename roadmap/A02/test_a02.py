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


def test_every_step_has_a_done_when_that_code_can_check(space):
    space.run_tool("save_plan", {"files": ["cart.py", "cart.py", "nope.py"]})
    steps = space.state()["steps"]
    assert [s["file"] for s in steps] == ["cart.py"]
    assert steps[0]["done_when"] == {"not_contains": "tinh_tong", "contains": "total"}


def test_a_failed_step_changes_the_plan_then_goes_to_a_person(space):
    space.run_tool("save_plan", {"files": ["cart.py", "report.py"]})
    for _ in range(3):
        with pytest.raises(ValueError, match="done_when not met"):
            space.run_tool("finish_step", {"file": "cart.py"})
    state = space.state()
    assert [s["file"] for s in state["steps"]] == ["report.py", "cart.py"] and len(state["replans"]) == 3
    assert state["steps"][-1]["status"] == "blocked" and "cart.py" in space.unfinished()


def test_a_crash_before_the_checkpoint_does_not_repeat_the_side_effect(space):
    space.run_tool("save_plan", {"files": ["cart.py"]})
    space.run_tool("write_file", {"path": "cart.py", "content": "from math_utils import total\n"})
    with pytest.raises(Interrupted):
        Workspace(space.work, crash_before_save="cart.py").run_tool("finish_step", {"file": "cart.py"})
    again = Workspace(space.work)
    assert again.state()["steps"][0]["status"] == "todo"  # the checkpoint was not written
    assert "already there" in again.run_tool("finish_step", {"file": "cart.py"})
    assert (space.work / "CHANGELOG.md").read_text(encoding="utf-8").count("cart.py\n") == 1


def test_a_done_step_is_not_written_again(space):
    space.run_tool("save_plan", {"files": ["cart.py"]})
    space.run_tool("write_file", {"path": "cart.py", "content": "from math_utils import total\n"})
    with pytest.raises(Interrupted):
        space.run_tool("finish_step", {"file": "cart.py"})
    assert space.run_tool("write_file", {"path": "cart.py", "content": "broken"}).startswith("skipped")
    assert "total" in (space.work / "cart.py").read_text(encoding="utf-8")


def test_the_saved_recovery_runs_keep_one_changelog_line_per_step():
    from plan_agent import ROOT
    lines = (ROOT / "runs" / "run4-recovered.changelog.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) == len({line.split("]")[0] for line in lines}) == len(PROJECT)
    state = json.loads((ROOT / "runs" / "run4-recovered.state.json").read_text(encoding="utf-8"))
    assert state["replans"] and all(s["status"] == "done" for s in state["steps"])
