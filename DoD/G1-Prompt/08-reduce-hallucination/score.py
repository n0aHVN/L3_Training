"""Score the two saved QA outputs and verify their quotes. Usage: python score.py"""
import html
import json
import re

from dataset import DATA, ROOT, RUNS_DIR

ABSTAIN = re.compile(r"insufficient|unknown|not (specif|stat|mention|provid|list|say|cover this|address)|n't (specif|stat|mention|say)|no information|contact", re.I)
def output(run: str) -> str:
    return (RUNS_DIR / run / "output.txt").read_text(encoding="utf-8")


def pct(n: int, total: int) -> float:
    return round(100 * n / total, 1)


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


def results() -> dict:
    return {r: score_qa(r) for r in ("qa-v1", "qa-v2")}


def main() -> None:
    text = json.dumps(results(), indent=2, ensure_ascii=False)
    (ROOT / "results.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
