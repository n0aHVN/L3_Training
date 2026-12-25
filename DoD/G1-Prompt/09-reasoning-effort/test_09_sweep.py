"""The sweep, with a fake client: no key and no network."""
import importlib.util
import json
from pathlib import Path

from g1 import score
from g1.prepare import load_jsonl

spec = importlib.util.spec_from_file_location("sweep_09", Path(__file__).with_name("sweep.py"))
sweep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sweep)

PERFECT = json.dumps({"results": [
    {"id": c["id"], "status": "ok" if c["expected"]["category"] else "cannot_extract",
     "category": c["expected"]["category"] or None, "severity": c["expected"]["severity"] or None,
     "component": c["expected"]["component"] or None, "evidence_quote": None, "confidence": 0.9}
    for c in load_jsonl("triage_holdout.jsonl")]})


class FakeClient:
    def __init__(self):
        self.bodies = []

    def __call__(self, body):
        self.bodies.append(body)
        prompt = body["messages"][0]["content"]
        refuse = "<thinking>" in prompt or "thinking tag" in prompt
        text = None if refuse else PERFECT if "<reports>" in prompt else "not json"
        choice = {"finish_reason": "content_filter" if refuse else "stop", "message": {"content": text}}
        return {"model": body["model"], "choices": [choice],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1}}


def test_sweep_scores_stops_after_a_refusal_and_does_not_resend(tmp_path, monkeypatch):
    monkeypatch.setattr(score, "RUNS_DIR", tmp_path / "runs")
    client = FakeClient()
    rows = sweep.main(client, out=tmp_path, model="v/m")
    by = {(r["route"], r["effort"], r["repeat"]): r for r in rows}
    assert len(rows) == 18
    assert by["triage", "low", "a"]["accuracy_pct"] == 100.0
    assert by["policy_qa", "low", "a"]["error"].startswith("unreadable output")
    assert by["sla_credit", "low", "a"]["status"] == "not measured: refusal"
    assert sum("thinking tag" in b["messages"][0]["content"] for b in client.bodies) == 1
    assert len(client.bodies) == 13
    assert [b["reasoning"]["effort"] for b in client.bodies[:2]] == ["low", "low"]
    sweep.main(client, out=tmp_path, model="v/m")
    assert len(client.bodies) == 13
