"""Scorers that sweep.py applies to each route."""
import html
import json
import re

from dataset import DATA, RUNS_DIR, load_jsonl
from validate import OutputRejected, check_schema, record_errors

FIELDS = ("category", "severity", "component")
ABSTAIN = re.compile(r"insufficient|unknown|not (specif|stat|mention|provid|list|say|cover this|address)|n't (specif|stat|mention|say)|no information|contact", re.I)
def output(run: str) -> str:
    return (RUNS_DIR / run / "output.txt").read_text(encoding="utf-8")


def pct(n: int, total: int) -> float:
    return round(100 * n / total, 1)


def score_triage(run: str) -> dict:
    cases = load_jsonl("triage_holdout.jsonl")
    try:
        rows = {r["id"]: r for r in check_schema(output(run))}
    except OutputRejected as e:
        return {"schema_valid_pct": 0.0, "error": str(e)}
    got = {c["id"]: rows.get(c["id"], {}) for c in cases}
    result = {"schema_valid_pct": pct(sum(bool(r) for r in got.values()), len(cases))}
    result["rules_valid_pct"] = pct(sum(bool(got[c["id"]]) and not record_errors(got[c["id"]], c["text"]) for c in cases), len(cases))
    for f in FIELDS:
        result[f"{f}_pct"] = pct(sum(got[c["id"]].get(f, "") == c["expected"][f] for c in cases), len(cases))
    wrong = [c["id"] for c in cases if any(got[c["id"]].get(f, "") != c["expected"][f] for f in FIELDS)]
    result["exact_match_pct"] = pct(len(cases) - len(wrong), len(cases))
    result["wrong"] = wrong
    return result


def verified(row: dict, docs: dict[str, str]) -> bool:
    """Code verifier: every quote has to exist in the document it names."""
    quotes = row.get("quotes") or []
    return bool(quotes) and all(html.unescape(q["quote"]) in docs.get(q["doc"], "") for q in quotes)


def score_qa(run: str) -> dict:
    data = json.loads((DATA / "policy_qa.json").read_text(encoding="utf-8"))
    docs = {d["id"]: d["text"] for d in data["documents"]}
    rows = {r["id"]: r for r in json.loads(output(run))["results"]}
    layered = "status" in next(iter(rows.values()))
    details, correct, abstained, good_abstain, false_abstain, retracted = {}, 0, 0, 0, 0, 0
    for q in data["questions"]:
        row = rows.get(q["id"], {})
        answer = row.get("answer") or ""
        if layered:
            abstain = row.get("status") == "insufficient_evidence"
            if not abstain and not verified(row, docs):
                abstain, retracted = True, retracted + 1
        else:
            abstain = q["any_of"] is None and bool(ABSTAIN.search(answer))
        ok = abstain if q["any_of"] is None else (not abstain and any(k in answer.lower().replace("-month", " months") for k in q["any_of"]))
        abstained += abstain
        good_abstain += abstain and q["any_of"] is None
        false_abstain += abstain and q["any_of"] is not None
        correct += ok
        details[q["id"]] = {"answer": row.get("answer"), "abstained": abstain, "correct": ok}
    unanswerable = sum(q["any_of"] is None for q in data["questions"])
    n = len(data["questions"])
    return {"accuracy_pct": pct(correct, n), "abstention_rate_pct": pct(abstained, n),
            "expected_abstention_pct": pct(unanswerable, n),
            "correct_abstentions": f"{good_abstain}/{unanswerable}", "false_abstentions": false_abstain,
            "retracted_by_verifier": retracted, "details": details}


def sla_credit(case: dict) -> float:
    uptime = (43200 - (case["downtime"] - case["maintenance"])) / 43200 * 100
    rate = 0 if uptime >= 99.9 else 0.10 if uptime >= 99 else 0.25 if uptime >= 95 else 1
    return round(case["fee"] * rate, 2)


def parse_tagged(raw: str) -> dict[str, dict]:
    """Split the audit trace from the answer that code uses."""
    pattern = r'<result id="(\w+)">\s*<thinking>(.*?)</thinking>\s*<answer>(.*?)</answer>\s*</result>'
    return {i: {"thinking": t.strip(), "answer": a.strip()} for i, t, a in re.findall(pattern, raw, re.S)}


def score_sla(run: str) -> dict:
    cases = json.loads((DATA / "sla_cases.json").read_text(encoding="utf-8"))
    got = parse_tagged(output(run))
    details = {}
    for c in cases:
        answer = got.get(c["id"], {}).get("answer", "")
        try:
            ok = abs(float(answer) - sla_credit(c)) < 0.005
        except ValueError:
            ok = False
        details[c["id"]] = {"answer": answer, "expected": sla_credit(c), "correct": ok}
    return {"accuracy_pct": pct(sum(d["correct"] for d in details.values()), len(cases)),
            "with_trace": sum(bool(g["thinking"]) for g in got.values()), "details": details}
