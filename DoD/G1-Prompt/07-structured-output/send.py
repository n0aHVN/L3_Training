"""Send both machine-read requests and check what comes back.

Usage, from DoD/G1-Prompt: python 07-structured-output/send.py
A saved response is checked again without a new call; delete it to resend.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

from g1.api import (load_json, load_model, make_client, message_of, reply_text, same_model, save_json,
                    send, stop_of, usage_of)
from g1.prepare import load_jsonl, only
from g1.render import log_call, render
from g1.validate import OutputRejected, needs_human, validate_batch
from request import strict_tool_request, structured_output_request

OUT = HERE / "responses"
BUILDERS = {"structured_output": structured_output_request, "strict_tool": strict_tool_request}
STOP = {"structured_output": "stop", "strict_tool": "tool_calls"}


def check(kind: str, response: dict, reports: dict[str, str]) -> dict:
    """Accept the data only after the stop reason, the schema and the business rules."""
    stop = stop_of(response)
    if stop != STOP[kind]:
        return {"accepted": False, "error": f"finish_reason {stop}"}
    if kind == "strict_tool":
        calls = [c["function"] for c in message_of(response).get("tool_calls") or []
                 if c["function"]["name"] == "record_triage"]
        if len(calls) != 1:
            return {"accepted": False, "error": f"expected 1 record_triage call, got {len(calls)}"}
        raw = calls[0]["arguments"]
    else:
        raw = reply_text(response)
    try:
        rows = validate_batch(raw, reports)
    except OutputRejected as e:
        return {"accepted": False, "error": str(e)}
    return {"accepted": True, "records": len(rows),
            "cannot_extract": [r["id"] for r in rows if r["status"] == "cannot_extract"],
            "needs_human": {r["id"]: needs_human(r) for r in rows if needs_human(r)}}


def main(client=None, out: Path = OUT, model: str | None = None) -> dict:
    cases = only(load_jsonl("triage_holdout.jsonl"), "id", "text")
    reports = {c["id"]: c["text"] for c in cases}
    prompt, meta = render("triage", 2, reports=cases)
    results = {}
    paths = [out / f"{kind}.json" for kind in BUILDERS]
    if not all(p.exists() for p in paths):
        model = model or load_model()
        same_model(paths, model)
    for kind, build in BUILDERS.items():
        saved = out / f"{kind}.json"
        if saved.exists():
            response = load_json(saved)
        else:
            client = client or make_client()
            log_call(meta, path=out / "calls.jsonl", run=kind, model=model, effort="default")
            response = send(client, build(prompt, model))
            save_json(saved, response)
        results[kind] = check(kind, response, reports) | usage_of(response) | {
            "model": response.get("model"), "provider": response.get("provider"),
            "latency_s": response["latency_s"]}
    save_json(out / "results.json", results)
    return results


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
