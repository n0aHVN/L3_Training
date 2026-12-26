"""Outcome evaluation: the same tasks without and with the skill, graded from the files left behind.

Round 1 (tasks.json): write a case from a description. Round 2 (tasks-round2.json): add a draft that breaks the rules.

    python evaluate.py          run what is missing, then score
    python evaluate.py score    score the saved runs only (no model, no key)
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "add-eval-case" / "scripts")]
from case_rules import TASKS, check  # noqa: E402

SKILL = ROOT / "add-eval-case"
FIXTURES = ROOT / "fixtures"
MODEL = "anthropic/claude-haiku-5.5"
REPEATS = ("a", "b")
ARMS = ("baseline", "skill")
ROUNDS = {"round1": "tasks.json", "round2": "tasks-round2.json"}


def grade(task: dict, after: dict[str, str]) -> list[str]:
    """Problems of the files after a run; an empty list is a pass."""
    before = {t: json.loads((FIXTURES / f"{t}.json").read_text(encoding="utf-8")) for t in TASKS}
    now = {}
    for name in TASKS:
        try:
            now[name] = json.loads(after[name])
        except (ValueError, KeyError):
            return [f"{name}.json is missing or not valid JSON"]
    for name in TASKS:
        # Every old case is still there, unchanged and in the same order. The new one may sit anywhere in the list.
        if not isinstance(now[name], list) or [c for c in now[name] if c in before[name]] != before[name]:
            return [f"existing cases of {name}.json changed"]
    added = {name: [c for c in now[name] if c not in before[name]] for name in TASKS}
    if sum(map(len, added.values())) != 1 or len(added[task["task"]]) != 1:
        return [f"expected exactly one new case in {task['task']}.json"]
    case = added[task["task"]][0]
    used = {c["id"] for group in before.values() for c in group}
    problems = check(task["task"], case, used)
    if problems:
        return [f"breaks the loader rules: {p}" for p in problems]
    if case["split"] != task["split"]:
        problems.append(f"split {case['split']}, wanted {task['split']}")
    if case["answerable"] is not task["answerable"]:
        problems.append("wrong answerable")
    for key, value in task["expected"].items():
        if case["expected"].get(key) != value:
            problems.append(f"expected.{key} is {case['expected'].get(key)!r}, wanted {value!r}")
    if "unreadable" in task and sorted(case["input"]["unreadable"]) != task["unreadable"]:
        problems.append("wrong unreadable")
    return problems


def run_missing() -> None:
    from agent import make_project, run
    from api import make_client, save_json

    client = None
    for task in [t for name in ROUNDS.values() for t in json.loads((ROOT / name).read_text(encoding="utf-8"))]:
        for arm in ARMS:
            for repeat in REPEATS:
                path = ROOT / "runs" / f"{task['id']}-{arm}-{repeat}.json"
                if path.exists():
                    continue
                client = client or make_client()
                with tempfile.TemporaryDirectory() as temp:
                    project = make_project(FIXTURES, Path(temp) / "project")
                    trace = run(client, MODEL, task["request"], project, SKILL if arm == "skill" else None)
                    trace["files"] = {t: (project / "evaluation" / "cases" / f"{t}.json").read_text(encoding="utf-8")
                                      for t in TASKS}
                save_json(path, trace)
                print(path.name, "problems:", grade(task, trace["files"]), flush=True)


def score() -> dict:
    results = {"model": MODEL, "runs": {}, "summary": {}}
    for round_name, filename in ROUNDS.items():
        tasks = json.loads((ROOT / filename).read_text(encoding="utf-8"))
        for arm in ARMS:
            passed = total = used_script = turns = 0
            cost = 0.0
            for task in tasks:
                for repeat in REPEATS:
                    trace = json.loads((ROOT / "runs" / f"{task['id']}-{arm}-{repeat}.json").read_text(encoding="utf-8"))
                    problems = grade(task, trace["files"])
                    results["runs"][f"{task['id']}-{arm}-{repeat}"] = problems
                    total += 1
                    passed += not problems
                    used_script += any(s["tool"] == "run_skill_script" and "add_case" in s["args"].get("path", "")
                                       and s["result"].startswith("exit code 0") for s in trace["steps"])
                    cost += sum(u["cost_credits"] or 0 for u in trace["usage"])
                    turns += len(trace["usage"])
            results["summary"].setdefault(round_name, {})[arm] = {
                "passed": passed, "runs": total, "added_with_script": used_script, "model_calls": turns,
                "cost_usd": round(cost, 5)}
    return results


if __name__ == "__main__":
    from api import save_json

    if sys.argv[1:] != ["score"]:
        run_missing()
    results = score()
    save_json(ROOT / "results.json", results)
    print(json.dumps(results["summary"], indent=2))
    for name, problems in results["runs"].items():
        if problems:
            print(name, problems)
