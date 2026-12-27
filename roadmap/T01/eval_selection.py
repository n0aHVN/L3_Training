"""Does the model pick the right tool with valid arguments? 20 labelled requests, each twice.

    python eval_selection.py          call the model for what is missing, then score
    python eval_selection.py score    score the saved replies only
Only the first reply is graded.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(ROOT))
import tools  # noqa: E402
from api import load_json, make_client, message_of, save_json, send, usage_of  # noqa: E402
from log_calls import MODEL, SYSTEM  # noqa: E402

REPEATS = ("a", "b")


def grade(case: dict, calls: list) -> dict:
    """selection: right tool (or none). arguments: every call valid. exact: also the labelled values."""
    names = [c["name"] for c in calls]
    selection = names == ([case["tool"]] if case["tool"] else [])
    valid = all(not tools.validate(c["name"], c["input"]) for c in calls)
    exact = selection and valid
    for key, value in case.get("args", {}).items():
        exact = exact and calls[0]["input"].get(key) == value
    for key, value in case.get("contains", {}).items():
        exact = exact and value in str(calls[0]["input"].get(key, "")).lower()
    return {"selection": selection, "arguments_valid": valid, "exact": bool(exact)}


def parse(raw: str):
    try:
        return json.loads(raw or "{}")
    except ValueError:
        return None


def score() -> dict:
    spec = load_json(ROOT / "cases.json")
    rows, cost = {}, 0.0
    for case in spec["cases"]:
        for repeat in REPEATS:
            saved = load_json(ROOT / "runs" / "eval" / f"{case['id']}-{repeat}.json")
            rows[f"{case['id']}-{repeat}"] = grade(case, saved["calls"])
            cost += saved["usage"]["cost_credits"] or 0
    rate = {k: round(sum(r[k] for r in rows.values()) / len(rows), 3) for k in ("selection", "arguments_valid", "exact")}
    return {"model": MODEL, "runs": len(rows), "threshold": spec["threshold"], **rate,
            "met": min(rate.values()) >= spec["threshold"], "cost_usd": round(cost, 5),
            "misses": [k for k, r in rows.items() if not r["exact"]]}


if __name__ == "__main__":
    if sys.argv[1:] != ["score"]:
        client = None
        for case in load_json(ROOT / "cases.json")["cases"]:
            for repeat in REPEATS:
                path = ROOT / "runs" / "eval" / f"{case['id']}-{repeat}.json"
                if path.exists():
                    continue
                client = client or make_client()
                response = send(client, {"model": MODEL, "max_tokens": 2000, "tools": tools.definitions(), "messages": [
                    {"role": "system", "content": SYSTEM}, {"role": "user", "content": case["request"]}]})
                message = message_of(response)
                calls = [{"name": c["function"]["name"], "input": parse(c["function"]["arguments"])}
                         for c in message.get("tool_calls") or []]
                save_json(path, {"request": case["request"], "calls": calls, "text": message.get("content"),
                                 "usage": usage_of(response)})
    results = score()
    save_json(ROOT / "results.json", results)
    print(json.dumps(results, indent=2))
