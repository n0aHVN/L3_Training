"""Load this folder's frozen data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RUNS_DIR = ROOT / "runs"


def load_jsonl(name: str) -> list[dict]:
    return [json.loads(x) for x in (DATA / name).read_text(encoding="utf-8").splitlines() if x]


def only(rows: list[dict], *keys: str) -> list[dict]:
    """Drop labels so that they never reach a prompt."""
    return [{k: r[k] for k in keys} for r in rows]


def plan() -> dict:
    """The prompt and data of each route, the same as in the earlier runs."""
    holdout = {"reports": only(load_jsonl("triage_holdout.jsonl"), "id", "text")}
    qa = json.loads((DATA / "policy_qa.json").read_text(encoding="utf-8"))
    qa_vars = {"documents": qa["documents"], "questions": only(qa["questions"], "id", "text")}
    cases = {"cases": json.loads((DATA / "sla_cases.json").read_text(encoding="utf-8"))}
    return {
        "triage-v2-a": ("triage", 2, holdout, "triage_holdout.jsonl"),
        "qa-v2": ("policy_qa", 2, qa_vars, "policy_qa.json"),
        "sla-v1": ("sla_credit", 1, cases, "sla_cases.json"),
    }
