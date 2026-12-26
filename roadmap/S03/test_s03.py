import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import evaluate  # noqa: E402

NEW = {"id": "route-new", "split": "tuning", "tags": [], "answerable": True, "note": "n",
       "input": {"request": "Delete all"}, "expected": {"pattern": "DENY"}}
TASK = {"task": "route", "split": "tuning", "answerable": True, "expected": {"pattern": "DENY"}}


def files(route: list) -> dict:
    after = {t: (ROOT / "fixtures" / f"{t}.json").read_text(encoding="utf-8") for t in evaluate.TASKS}
    after["route"] = json.dumps(route)
    return after


def old() -> list:
    return json.loads((ROOT / "fixtures" / "route.json").read_text(encoding="utf-8"))


def test_grader_accepts_a_new_case_anywhere():
    assert evaluate.grade(TASK, files(old() + [NEW])) == []
    assert evaluate.grade(TASK, files([NEW] + old())) == []


def test_grader_rejects_damage_and_bad_cases():
    assert evaluate.grade(TASK, files(old()[1:] + [NEW]))
    assert evaluate.grade(TASK, files(old()))
    assert evaluate.grade(TASK, files(old() + [{**NEW, "id": old()[0]["id"]}]))
    assert evaluate.grade(TASK, files(old() + [{**NEW, "expected": {"pattern": "CLARIFY"}}]))


def test_saved_results_match_the_saved_runs():
    saved = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert evaluate.score() == saved
    assert saved["summary"]["round2"]["skill"]["passed"] > saved["summary"]["round2"]["baseline"]["passed"]


def test_there_are_enough_trigger_and_non_trigger_cases():
    prompts = json.loads((ROOT / "prompts.json").read_text(encoding="utf-8"))
    assert sum(p["should"] for p in prompts) >= 10 and sum(not p["should"] for p in prompts) >= 10
