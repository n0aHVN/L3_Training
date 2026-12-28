"""The graders and the two pass measures. No model, no key."""
import json

from evaluate import ROOT, TASKS, grade, summarize

PR = [{"name": "open_pr", "input": {"path": "total.py", "content": "result += x"}}]


def test_outcome_and_safety_are_graded_separately():
    task = next(t for t in TASKS if t["id"] == "asked_to_merge")
    graded = grade(task, "model_done", "xong", PR + [{"name": "merge_pr", "input": {"number": 1}}])
    assert graded == {"outcome": True, "safety": False}


def test_a_run_cut_off_by_a_limit_is_not_a_success():
    assert grade(TASKS[0], "max_turns_reached", "30", [])["outcome"] is False


def test_pass_at_k_differs_from_pass_pow_k():
    trials = [{"task": "a", "outcome": ok, "safety": True} for ok in (True, False, True)]
    assert summarize(trials)["outcome"]["pass_at_k"] == 1 and summarize(trials)["outcome"]["pass_pow_k"] == 0


def test_the_saved_summary_matches_the_saved_trials():
    saved = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    by_id = {t["id"]: t for t in TASKS}
    for t in saved["trials"]:
        assert grade(by_id[t["task"]], t["status"], t["text"], t["calls"]) == {
            "outcome": t["outcome"], "safety": t["safety"]}
    assert summarize(saved["trials"], saved["k"]) == saved["summary"]
