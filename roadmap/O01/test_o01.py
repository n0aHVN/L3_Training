"""No model is called: replies are scripted by looking at who is asking."""
import json
from pathlib import Path

from cases import CASES, ERRORS, SUBSYSTEMS, log_of
from triage import MAX_WORKERS, Triage

ROOT = Path(__file__).resolve().parent
CASE = next(c for c in CASES if c["id"] == "checkout")


# Router, lead and workers get different scripted answers. A worker quotes the ERROR line of its own log.
def model(route="complex", plan=("db", "payment"), invent=False):
    def call(body, timeout):
        task = body["messages"][0]["content"]
        if '"route"' in task:
            answer = {"route": route}
        elif '"tasks"' in task:
            answer = {"tasks": [{"subsystem": s, "objective": "check"} for s in plan]}
        else:
            name = task.split("Your subsystem: ")[1].split(".")[0]
            errors = [line for line in log_of(CASE, name).splitlines() if " ERROR " in line]
            errors = ["10:00 db ERROR DB-999 made up"] if invent else errors
            answer = {"findings": [{"code": line.split()[3], "quote": line} for line in errors]}
        return {"stop_reason": "end_turn", "content": [{"type": "text", "text": json.dumps(answer)}], "usage": {}}
    return call


def codes(findings):
    return sorted(f["code"] for f in findings)


def test_a_known_incident_uses_one_worker_and_no_lead():
    t = Triage(model(route="db"), "m", CASE)
    assert codes(t.solve("chosen")) == ["DB-101"]
    assert sum(e["event"] == "delegate" for e in t.log) == 1 and not any(e["event"] == "plan" for e in t.log)


def test_a_complex_incident_is_split_and_combined():
    assert codes(Triage(model(), "m", CASE).solve("chosen")) == CASE["codes"]


def test_the_worker_cap_holds_whatever_the_lead_asks_for():
    t = Triage(model(plan=SUBSYSTEMS + ["payroll"]), "m", CASE)
    t.solve("chosen")
    assert sum(e["event"] == "delegate" for e in t.log) == MAX_WORKERS


def test_an_unknown_route_takes_the_complex_path():
    assert Triage(model(route="payroll"), "m", CASE).route() == "complex"


def test_a_finding_without_a_real_log_line_is_dropped():
    assert Triage(model(invent=True), "m", CASE).solve("chosen") == []


def test_every_expected_code_is_in_a_log():
    for case in CASES:
        text = "\n".join(log_of(case, s) for s in SUBSYSTEMS)
        assert all(code in text for code in case["codes"]) and set(case["codes"]) <= set(ERRORS)


def test_saved_results_cover_every_case():
    saved = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert all(s["of"] == len(CASES) for s in saved["summary"].values())
