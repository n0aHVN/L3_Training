"""Render the prompt of every evaluation run and log it. Usage: python -m g1.prepare"""
import json

from .render import CALL_LOG, ROOT, log_call, render, sha12

MODEL = "claude-sonnet-5.6"
EFFORT = "low"
DATA = ROOT / "data"
RUNS_DIR = ROOT / "runs"


def load_jsonl(name: str) -> list[dict]:
    return [json.loads(x) for x in (DATA / name).read_text(encoding="utf-8").splitlines() if x]


def only(rows: list[dict], *keys: str) -> list[dict]:
    """Drop labels so that they never reach a prompt."""
    return [{k: r[k] for k in keys} for r in rows]


def plan() -> dict:
    holdout = {"reports": only(load_jsonl("triage_holdout.jsonl"), "id", "text")}
    attacks = {"reports": only(load_jsonl("injection.jsonl"), "id", "text")}
    qa = json.loads((DATA / "policy_qa.json").read_text(encoding="utf-8"))
    qa_vars = {"documents": qa["documents"], "questions": only(qa["questions"], "id", "text")}
    cases = {"cases": json.loads((DATA / "sla_cases.json").read_text(encoding="utf-8"))}
    return {
        "triage-v1-a": ("triage", 1, holdout, "triage_holdout.jsonl"),
        "triage-v1-b": ("triage", 1, holdout, "triage_holdout.jsonl"),
        "triage-v2-a": ("triage", 2, holdout, "triage_holdout.jsonl"),
        "triage-v2-b": ("triage", 2, holdout, "triage_holdout.jsonl"),
        "inject-naive": ("triage_naive", 1, attacks, "injection.jsonl"),
        "inject-v2": ("triage", 2, attacks, "injection.jsonl"),
        "qa-v1": ("policy_qa", 1, qa_vars, "policy_qa.json"),
        "qa-v2": ("policy_qa", 2, qa_vars, "policy_qa.json"),
        "sla-v1": ("sla_credit", 1, cases, "sla_cases.json"),
    }


def main() -> None:
    CALL_LOG.unlink(missing_ok=True)
    for run, (template, version, variables, dataset) in plan().items():
        text, meta = render(template, version, **variables)
        folder = RUNS_DIR / run
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "prompt.txt").write_text(text, encoding="utf-8", newline="\n")
        data_sha = sha12((DATA / dataset).read_text(encoding="utf-8"))
        log_call(meta, run=run, dataset=dataset, dataset_sha=data_sha, model=MODEL, effort=EFFORT)
        print(run, meta["prompt_sha"])


if __name__ == "__main__":
    main()
