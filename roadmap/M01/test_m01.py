"""No model is called: a scripted session writes the files, git and the grader are real."""
import json
from pathlib import Path

import pytest

import coordinate
from grade import BREAKS, grade, listed, safe
from session import run_session

ROOT = Path(__file__).resolve().parent
PRICE = (ROOT / "project" / "price.py").read_text(encoding="utf-8")
GOOD = {
    "test_price.py": "import pytest\nfrom price import addTax, discount, total\n\ndef test_all():\n"
                     "    assert discount(100, 10) == 90 and addTax(100) == 110 and total([]) is None\n"
                     "    with pytest.raises(ValueError):\n        discount(1, 101)\n",
    "docs.md": "discount raises ValueError. addTax has rate 0.1. total returns None for an empty list.",
    "review.md": "addTax | 1 | name\naddTax | 2 | fraction\naddTax | 3 | negative\ntotal | 4 | None",
}


def test_grader_gives_full_points_only_for_good_work():
    assert grade(PRICE, GOOD)["total"] == 13
    assert grade(PRICE, {})["total"] == 0
    assert listed(GOOD["review.md"]) == BREAKS


def test_model_written_tests_with_other_imports_are_not_run():
    assert not safe("import os\nos.remove('x')") and not safe("open('x')") and safe(GOOD["test_price.py"])


def test_a_session_cannot_write_the_file_of_another_session(tmp_path):
    replies = [{"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "1", "name": "write_file",
                                                          "input": {"path": p, "content": "x"}}]}
               for p in ("docs.md", "price.py", "review.md")] + [{"stop_reason": "end_turn", "content": []}]
    result, events = run_session(lambda body, timeout: replies.pop(0), "m", tmp_path, ["review"])
    assert [e["is_error"] for e in events if e["event"] == "tool"] == [True, True, False]
    assert result["status"] == "verified_done" and [p.name for p in tmp_path.iterdir()] == ["review.md"]


def test_two_owners_of_one_file_are_refused_before_the_start():
    with pytest.raises(ValueError):
        coordinate.check_owners({"a": ["docs"], "b": ["docs"]})


def test_worktrees_merge_and_a_collision_stops_the_merge(tmp_path):
    sessions = {"docs": ["docs"], "review": ["review"]}
    main = coordinate.make_repo(tmp_path, sessions)
    for name, file in (("docs", "docs.md"), ("review", "review.md")):
        (tmp_path / name / file).write_text(GOOD[file], encoding="utf-8")
        coordinate.git(tmp_path / name, "add", ".")
        coordinate.git(tmp_path / name, "commit", "-q", "-m", name)
    done = coordinate.integrate(main, sessions)
    assert done["merged"] and done["shared_tests"] and not done["collisions"]
    for name in sessions:
        (tmp_path / name / "same.md").write_text(name, encoding="utf-8")
        coordinate.git(tmp_path / name, "add", ".")
        coordinate.git(tmp_path / name, "commit", "-q", "-m", name)
    assert coordinate.integrate(main, sessions)["collisions"] == ["same.md"]


def test_saved_runs_had_no_collision():
    report = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert all(r["merged"] and r["shared_tests"] and not r["collisions"] for r in report["runs"])
