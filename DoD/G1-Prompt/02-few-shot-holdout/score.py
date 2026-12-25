"""Score the four saved triage outputs. Usage: python score.py"""
import json

from dataset import ROOT, RUNS_DIR, load_jsonl
from validate import OutputRejected, check_schema, record_errors

FIELDS = ("category", "severity", "component")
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


def results() -> dict:
    return {r: score_triage(r) for r in ("triage-v1-a", "triage-v1-b", "triage-v2-a", "triage-v2-b")}


def main() -> None:
    text = json.dumps(results(), indent=2, ensure_ascii=False)
    (ROOT / "results.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
