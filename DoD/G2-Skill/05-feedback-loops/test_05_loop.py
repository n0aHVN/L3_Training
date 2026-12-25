"""The workflow and its bounded loop, and errors good enough to act on."""
import re
import sys
from pathlib import Path

SKILL = Path(__file__).parent / "bug-report-triage"
sys.path.insert(0, str(SKILL / "scripts"))

from validate_records import check

TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")


def test_there_is_one_default_workflow_as_a_checklist():
    block = re.search(r"## Workflow\n(.*?)\n## ", TEXT, re.S)[1]
    assert [int(n) for n in re.findall(r"- \[ \] (\d)\.", block)] == [1, 2, 3, 4, 5]


def test_every_loop_states_its_cap_and_what_to_report():
    assert "Stop after 3 failed rounds. Reply with the remaining errors" in TEXT
    assert "at most 2 more times" in TEXT and "report that the records are not validated" in TEXT


def test_validate_fix_validate_ends_with_ok():
    reports = [{"id": "a", "text": "Web cart: the icon is off centre."}]
    row = {"id": "a", "status": "ok", "category": "ui", "severity": "S3", "component": "Web cart",
           "evidence_quote": "icon off centre", "confidence": 0.9}
    errors = check({"reports": reports, "results": [row]})
    assert len(errors) == 2 and "surface/area" in errors[0] and "word for word" in errors[1]
    row |= {"component": "web/cart", "evidence_quote": "the icon is off centre"}
    assert check({"reports": reports, "results": [row]}) == []
