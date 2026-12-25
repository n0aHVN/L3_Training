"""Effort sweep per route on the frozen evaluation sets.

Usage, from DoD/G1-Prompt: python 09-reasoning-effort/sweep.py
A saved response is scored again without a new call. A refused route is not sent again,
and no fallback model is used, because it would change the model being measured.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from g1 import score
from g1.api import (load_json, load_model, make_client, reply_text, same_model, save_json, send, stop_of,
                    usage_of)
from g1.prepare import plan
from g1.render import log_call, render

EFFORTS = ("low", "medium", "high")
REPEATS = ("a", "b")
# route -> the earlier run whose prompt and data it reuses, scorer, accuracy field
ROUTES = {
    "triage": ("triage-v2-a", score.score_triage, "exact_match_pct"),
    "policy_qa": ("qa-v2", score.score_qa, "accuracy_pct"),
    "sla_credit": ("sla-v1", score.score_sla, "accuracy_pct"),
}


def grade(route: str, run: str, response: dict) -> dict:
    stop = stop_of(response)
    if stop == "refusal":
        return {"status": "not measured: refusal"}
    if stop != "stop":
        return {"status": f"not measured: finish_reason {stop}"}
    _, scorer, field = ROUTES[route]
    try:
        full = scorer(run)
    except (ValueError, KeyError, TypeError, StopIteration) as e:
        return {"status": "measured", "accuracy_pct": 0.0, "error": f"unreadable output: {e!r}"}
    extra = {k: full[k] for k in ("schema_valid_pct", "abstention_rate_pct", "with_trace", "wrong") if k in full}
    return {"status": "measured", "accuracy_pct": full.get(field, 0.0)} | extra


def main(client=None, out: Path = HERE, model: str | None = None) -> list[dict]:
    rows, refused = [], set()
    paths = [score.RUNS_DIR / f"api-{route}-{effort}-{repeat}" / "response.json"
             for repeat in REPEATS for effort in EFFORTS for route in ROUTES]
    if not all(p.exists() for p in paths):
        model = model or load_model()
        same_model(paths, model)
    for repeat in REPEATS:
        for effort in EFFORTS:
            for route, (source, _, _) in ROUTES.items():
                run = f"api-{route}-{effort}-{repeat}"
                folder = score.RUNS_DIR / run
                saved = folder / "response.json"
                head = {"route": route, "effort": effort, "repeat": repeat}
                if saved.exists():
                    response = load_json(saved)
                elif route in refused:
                    rows.append(head | {"status": "not measured: not sent after a refusal"})
                    continue
                else:
                    client = client or make_client()
                    template, version, variables, _ = plan()[source]
                    prompt, meta = render(template, version, **variables)
                    log_call(meta, path=out / "calls.jsonl", run=run, model=model, effort=effort)
                    response = send(client, {
                        "model": model, "max_tokens": 16000, "reasoning": {"effort": effort},
                        # A provider that would ignore the effort setting must not serve the run.
                        "provider": {"require_parameters": True},
                        "messages": [{"role": "user", "content": prompt}]})
                    save_json(saved, response)
                    (folder / "prompt.txt").write_text(prompt, encoding="utf-8", newline="\n")
                    (folder / "output.txt").write_text(reply_text(response), encoding="utf-8", newline="\n")
                if stop_of(response) == "refusal":
                    refused.add(route)
                rows.append(head | grade(route, run, response) | usage_of(response) | {
                    "model": response.get("model"), "latency_s": response["latency_s"]})
                print(rows[-1])
                save_json(out / "results.json", rows)
    save_json(out / "results.json", rows)
    return rows


if __name__ == "__main__":
    main()
