"""Trigger tests and outcome evaluation against a no-skill baseline.

Usage, from this folder: python evaluate.py
Saved responses in runs/ are scored again without a new call; delete them to rerun.
"""
import json
import sys
from pathlib import Path

from agent import TOOLS, discover, frontmatter, run, SYSTEM
from api import load_json, load_model, make_client, message_of, save_json, send, usage_of

HERE = Path(__file__).resolve().parent
SKILL = "bug-report-triage"
REPEATS = ("a", "b")
FIELDS = ("category", "severity", "component")
# Set before the first run, because the roadmap leaves the team threshold open.
MIN_PRECISION = MIN_RECALL = 0.9
# Both arms get the same task, with the field names and allowed values, so the format is not what differs.
TASK = """Triage the bug reports below for an online shop.
Return one raw JSON object and nothing else: {{"results": [{{"id": string, "status": "ok" | "cannot_extract",
"category": "functional" | "ui" | "performance" | "security" | "data" | null, "severity": "S1" | "S2" | "S3" | null,
"component": string | null, "evidence_quote": string | null, "confidence": number}}]}}
Use cannot_extract with nulls when a report does not say what went wrong.

{reports}"""


def skills() -> dict:
    return discover([HERE / SKILL, *sorted(p for p in (HERE / "catalog").iterdir())])


def cases() -> list[dict]:
    lines = (HERE / "data" / "triage_holdout.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(x) for x in lines if x]


def task() -> str:
    return TASK.format(reports="\n".join(f"{c['id']}: {c['text']}" for c in cases()))


def loads_skill(response: dict) -> str | None:
    for call in message_of(response).get("tool_calls") or []:
        if call["function"]["name"] == "load_skill":
            try:
                return json.loads(call["function"]["arguments"])["name"]
            except (ValueError, KeyError, TypeError):
                return "unreadable"
    return None


def score_triggers(rows: list[dict]) -> dict:
    tp = sum(r["trigger"] and r["loaded"] == SKILL for r in rows)
    fp = sum(not r["trigger"] and r["loaded"] == SKILL for r in rows)
    fn = sum(r["trigger"] and r["loaded"] != SKILL for r in rows)
    precision = round(tp / (tp + fp), 3) if tp + fp else 0.0
    recall = round(tp / (tp + fn), 3) if tp + fn else 0.0
    return {"prompts": len(rows), "precision": precision, "recall": recall,
            "passed": precision >= MIN_PRECISION and recall >= MIN_RECALL,
            "wrong": [r["id"] for r in rows if r["trigger"] != (r["loaded"] == SKILL)]}


def score_outcome(answer: str | None) -> dict:
    try:
        rows = {r["id"]: r for r in json.loads(answer.strip().removeprefix("```json").removesuffix("```"))["results"]}
    except (AttributeError, ValueError, KeyError, TypeError):
        rows = {}
    total = len(cases())
    result = {f"{f}_pct": 0 for f in FIELDS} | {"exact_pct": 0, "wrong": []}
    for case in cases():
        row, want = rows.get(case["id"], {}), case["expected"]
        same = {f: bool(row) and row.get(f) == want[f] for f in FIELDS}
        for f in FIELDS:
            result[f"{f}_pct"] += same[f]
        if all(same.values()):
            result["exact_pct"] += 1
        else:
            result["wrong"].append(case["id"])
    for key in [k for k in result if k.endswith("_pct")]:
        result[key] = round(100 * result[key] / total, 1)
    return result


def main(client=None, out: Path = HERE, model: str | None = None) -> dict:
    def ready():
        nonlocal client, model
        model = model or load_model()
        client = client or make_client()

    installed = skills()
    listing = "\n".join(f"- {n}: {frontmatter(f / 'SKILL.md')[0]['description']}" for n, f in installed.items())
    triggers = []
    for item in json.loads((HERE / "data" / "triggers.json").read_text(encoding="utf-8")):
        saved = out / "runs" / "triggers" / f"{item['id']}.json"
        if not saved.exists():
            ready()
            save_json(saved, send(client, {
                "model": model, "max_tokens": 4000, "tools": TOOLS, "provider": {"require_parameters": True},
                "messages": [{"role": "system", "content": SYSTEM.format(skills=listing)},
                             {"role": "user", "content": item["text"]}]}))
        response = load_json(saved)
        triggers.append(item | {"loaded": loads_skill(response), "usage": usage_of(response),
                                "model": response.get("requested_model")})
    outcome = {}
    for arm, arm_skills in (("baseline", {}), ("with_skill", installed)):
        for repeat in REPEATS:
            saved = out / "runs" / "outcome" / f"{arm}-{repeat}.json"
            if not saved.exists():
                ready()
                save_json(saved, {"model": model, **run(client, model, task(), arm_skills)})
            data = load_json(saved)
            outcome[f"{arm}-{repeat}"] = score_outcome(data["answer"]) | {
                "model": data["model"], "loaded": data["loaded"], "turns": data["turns"],
                "validator_runs": sum("validate_records" in t["what"] for t in data["trace"]),
                "cost_credits": round(sum(u["cost_credits"] or 0 for u in data["usage"]), 6)}
    models = {r["model"] for r in triggers} | {r["model"] for r in outcome.values()}
    if len(models) != 1:
        sys.exit(f"runs come from several models: {sorted(map(str, models))}")
    mean = lambda arm: round(sum(v["exact_pct"] for k, v in outcome.items() if k.startswith(arm)) / len(REPEATS), 1)
    results = {"model": models.pop(), "thresholds": {"precision": MIN_PRECISION, "recall": MIN_RECALL},
               "triggers": score_triggers(triggers), "outcome": outcome,
               "mean_exact_pct": {"baseline": mean("baseline"), "with_skill": mean("with_skill")}}
    save_json(out / "results.json", results)
    return results


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, ensure_ascii=False))
