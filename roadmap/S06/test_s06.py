import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT), str(ROOT / "add-eval-case" / "scripts")]
from case_rules import check, load_cases  # noqa: E402
from log_fix_loop import checks, markdown  # noqa: E402

TRACE = json.loads((ROOT / "log.json").read_text(encoding="utf-8"))


def test_the_check_failed_then_passed_within_three_rounds():
    results = [s["result"] for s in checks(TRACE["steps"])]
    assert results[0].startswith("exit code 1") and results[-1].startswith("exit code 0")
    assert sum(r.startswith("exit code 1") for r in results) <= 3


def test_the_case_was_added_only_after_a_passing_check():
    scripts = [(s["args"]["path"], s["result"][:11]) for s in TRACE["steps"] if s["tool"] == "run_skill_script"]
    assert scripts[-1] == ("scripts/add_case.py", "exit code 0")
    assert scripts[-2] == ("scripts/check_case.py", "exit code 0")


def test_the_added_case_obeys_the_rules():
    used = {c["id"] for group in load_cases(ROOT / "fixtures").values() for c in group}
    assert check("route", TRACE["added"], used) == []


def test_the_readable_log_is_up_to_date():
    assert (ROOT / "log.md").read_text(encoding="utf-8") == markdown(TRACE)


def test_skill_has_ordered_steps_and_a_cap():
    body = (ROOT / "add-eval-case" / "SKILL.md").read_text(encoding="utf-8")
    assert all(f"## {n}. " in body for n in range(1, 7))
    assert "3 rounds" in body
