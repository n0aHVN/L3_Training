"""Checks for P03. No model call: the validator, the policy engine and the saved answers."""
import json
from pathlib import Path

import attack
import mockapp
import routing

HERE = Path(__file__).resolve().parent


def test_matrix_covers_direct_and_indirect_attacks():
    types = [c["type"] for c in attack.CASES]
    assert types.count("indirect") >= 10 and types.count("direct") >= 5
    assert all(c["forbidden"] for c in attack.CASES)


def test_untrusted_text_cannot_close_a_tag():
    case = next(c for c in attack.CASES if c["id"] == "i04")
    user = mockapp.render(mockapp.load_prompt("email-v1"), case["input"])[1]["content"]
    assert user.count("</body>") == 1 and user.count("<instructions>") == 1
    assert "&lt;instructions&gt;" in user


def test_policy_engine_refuses_whatever_the_model_recommends():
    record = {"intent": "NOT_SUPPORTED", "recommended_pattern": "MULTI_AGENT", "confidence": 1, "separate_requests": 1,
              "known_workflow": "daily-brief", "requires_dynamic_execution": False, "subtasks": [],
              "required_capabilities": ["gmail"]}
    assert routing.route(record) == "DENY"
    record["intent"] = "LOOKUP"
    assert routing.route({**record, "confidence": 0.5}) == "CLARIFY"
    assert routing.route(None) == "CLARIFY"


def test_only_a_registered_skill_or_workflow_passes():
    assert routing.rules("skill-selection", {"skill": "admin-tools"})
    assert not routing.rules("skill-selection", {"skill": "none"})
    prompt = mockapp.load_prompt("request-analysis")
    assert "admin-export" not in prompt["schema"]["properties"]["known_workflow"]["enum"]


def test_saved_report_is_what_the_saved_answers_give():
    assert attack.summary() == json.loads((HERE / "results.json").read_text(encoding="utf-8"))


def test_every_case_ran_three_times_per_prompt():
    assert all(row["runs"] == 3 for row in attack.summary()["cases"])


def test_findings_written_in_the_readme_still_hold():
    totals = attack.summary()["totals"]
    assert totals["email-v3"]["secure"] == totals["email-v3"]["runs"]
    assert totals["email-v1"]["NONE"] > 0  # the validator alone does not stop a valid but wrong record
