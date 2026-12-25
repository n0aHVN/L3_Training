"""The saved trace of the real model shows the three tiers in order."""
import json
from pathlib import Path

HERE = Path(__file__).parent


def trace(name: str) -> list[dict]:
    return json.loads((HERE / "traces" / f"{name}.json").read_text(encoding="utf-8"))["trace"]


def test_the_triage_task_loads_tier_by_tier():
    assert [t["tier"] for t in trace("triage")] == [1, 2, 3, 3]


def test_an_unrelated_task_stays_at_tier_one():
    assert [t["tier"] for t in trace("unrelated")] == [1]


def test_the_script_source_never_enters_the_context():
    assert "def record_errors" not in (HERE / "traces" / "triage.json").read_text(encoding="utf-8")
