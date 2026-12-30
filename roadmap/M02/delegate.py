"""A parent hands out two review briefs, checks both results, and is compared with one agent doing both reviews."""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from agent import run_agent
from api import make_call, model_name
from contract import Brief, accept

ROOT = Path(__file__).resolve().parent
FILES = {"orders.py": (ROOT / "target" / "orders.py").read_text(encoding="utf-8")}
MAX_DEPTH, TRIALS = 1, 3
SECURITY = ["sql_injection", "hardcoded_secret", "unsafe_deserialization", "command_injection"]
PERFORMANCE = ["query_in_loop", "slow_lookup", "string_building_in_loop", "repeated_file_read"]
# The eight defects put into orders.py: category and a part of the line that proves it.
TRUTH = {"sql_injection": "SELECT * FROM orders", "hardcoded_secret": "DB_PASSWORD",
         "unsafe_deserialization": "pickle.loads", "command_injection": "shell=True",
         "query_in_loop": "SELECT * FROM items", "slow_lookup": "known_list",
         "string_building_in_loop": "text = text +", "repeated_file_read": "phone_rules.txt"}
BRIEFS = {
    "security": Brief("Review orders.py for security defects.", SECURITY, "performance, style, tests", ["orders.py"]),
    "performance": Brief("Review orders.py for performance defects.", PERFORMANCE, "security, style, tests", ["orders.py"]),
}
# The baseline gets the same information in one brief, and the budget of both workers together.
SINGLE = Brief("Review orders.py for security defects and for performance defects.", SECURITY + PERFORMANCE,
               "style, tests", ["orders.py"], max_findings=16, max_turns=10, token_budget=24000)
READ = {"name": "read_file", "description": "Read one input file.",
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"],
                         "additionalProperties": False}}


# Run one worker in a fresh context and check its result. One retry with a better brief, then it is reported as failed.
def delegate(call, model: str, name: str, brief: Brief, log: list, depth: int = 0) -> dict:
    if depth >= MAX_DEPTH:
        raise PermissionError("a worker may not delegate")

    # The worker can only read the inputs of its brief. There is no tool to write or to delegate.
    def run_tool(tool, args):
        if tool not in brief.tools or args.get("path") not in brief.inputs:
            raise PermissionError(f"not in the brief: {tool} {args}")
        return FILES[args["path"]]

    tokens = 0
    for attempt in (1, 2):
        log.append({"event": "brief", "worker": name, "attempt": attempt, "brief": asdict(brief)})
        result = run_agent(call, model, brief.text(), [READ], run_tool, max_turns=brief.max_turns,
                           token_budget=brief.token_budget, deadline_s=brief.seconds, max_output=2500,
                           log=lambda e: log.append({**e, "worker": name}))
        tokens += result["tokens"]
        good, bad, error = accept(brief, result["text"], FILES) if result["status"] == "model_done" else (
            [], [], f"stopped with {result['status']}")
        log.append({"event": "contract", "worker": name, "attempt": attempt, "accepted": len(good), "rejected": bad,
                    "error": error})
        if not error:
            return {"worker": name, "status": "ok", "attempts": attempt, "tokens": tokens, "findings": good}
        brief = replace(brief, correction=error)
    return {"worker": name, "status": "failed", "attempts": 2, "tokens": tokens, "findings": [], "error": error}


# How many of the eight defects were found, and how many accepted findings point at something else.
def score(findings: list) -> dict:
    hits = {f["category"] for f in findings if TRUTH[f["category"]] in f["quote"]}
    return {"found": len(hits), "missed": sorted(set(TRUTH) - hits),
            "wrong": sum(TRUTH[f["category"]] not in f["quote"] for f in findings)}


# One review, by two workers at the same time or by one agent. The parent only collects accepted findings.
def review(call, model: str, label: str, briefs: dict) -> dict:
    log, start = [{"event": "start", "model": model}], time.monotonic()
    with ThreadPoolExecutor(max_workers=2) as pool:
        back = list(pool.map(lambda b: delegate(call, model, b[0], b[1], log), briefs.items()))
    row = {"run": label, "seconds": round(time.monotonic() - start, 1), "tokens": sum(b["tokens"] for b in back),
           "failed_workers": [b["worker"] for b in back if b["status"] == "failed"],
           "retries": sum(b["attempts"] - 1 for b in back), **score([f for b in back for f in b["findings"]])}
    log.extend({"event": "returned", **b} for b in back)
    (ROOT / "runs" / f"{label}.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in log), encoding="utf-8")
    return row


# Three trials each way, run at the same time.
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    call, model = make_call(), model_name()
    jobs = [(f"{kind}-{n}", briefs) for n in range(1, TRIALS + 1)
            for kind, briefs in (("workers", BRIEFS), ("single", {"single": SINGLE}))]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(lambda job: review(call, model, *job), jobs))
    mean = {}
    for kind in ("workers", "single"):
        mine = [r for r in rows if r["run"].startswith(kind)]
        mean[kind] = {k: round(sum(r[k] for r in mine) / len(mine), 2) for k in ("found", "wrong", "tokens", "seconds")}
    (ROOT / "results.json").write_text(json.dumps({"model": model, "defects": len(TRUTH), "mean": mean, "runs": rows},
                                                  indent=2) + "\n", encoding="utf-8")
    for row in rows:
        print(row)
    print(mean)


if __name__ == "__main__":
    main()
