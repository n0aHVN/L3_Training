"""The sender, with a fake client: no key and no network."""
import importlib.util
import json
import os
from pathlib import Path

import pytest

from g1.api import load_model, load_setting, send, stop_of
from g1.prepare import load_jsonl

spec = importlib.util.spec_from_file_location("send_07", Path(__file__).with_name("send.py"))
sender = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sender)

RECORDS = [{"id": c["id"], "status": "cannot_extract", "category": None, "severity": None,
            "component": None, "evidence_quote": None, "confidence": 0.9}
           for c in load_jsonl("triage_holdout.jsonl")]


def reply(finish, **message):
    return {"model": "v/m", "choices": [{"finish_reason": finish, "message": message}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1}}


class FakeClient:
    def __init__(self, finish=None):
        self.bodies, self.finish = [], finish

    def __call__(self, body):
        self.bodies.append(body)
        records = json.dumps({"results": RECORDS})
        if "tools" in body:
            call = {"type": "function", "function": {"name": "record_triage", "arguments": records}}
            return reply(self.finish or "tool_calls", content=None, tool_calls=[call])
        return reply(self.finish or "stop", content=records)


def test_both_requests_are_sent_checked_and_logged(tmp_path):
    results = sender.main(FakeClient(), out=tmp_path, model="v/m")
    assert [r["accepted"] for r in results.values()] == [True, True]
    assert len((tmp_path / "calls.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_a_saved_response_is_not_sent_again(tmp_path):
    client = FakeClient()
    sender.main(client, out=tmp_path, model="v/m")
    sender.main(client, out=tmp_path, model="v/m")
    assert len(client.bodies) == 2


def test_responses_of_two_models_are_never_mixed(tmp_path):
    client = FakeClient()
    sender.main(client, out=tmp_path, model="v/m")
    (tmp_path / "strict_tool.json").unlink()
    with pytest.raises(SystemExit):
        sender.main(client, out=tmp_path, model="v/other")
    assert len(client.bodies) == 2


def test_a_cut_off_reply_is_never_parsed(tmp_path):
    results = sender.main(FakeClient(finish="length"), out=tmp_path, model="v/m")
    assert not any(r["accepted"] for r in results.values())


def test_an_api_error_is_raised_and_never_saved(tmp_path):
    error = {"error": {"code": 402, "message": "no credits"}}
    with pytest.raises(SystemExit):
        sender.main(lambda body: dict(error), out=tmp_path, model="v/m")
    assert not (tmp_path / "structured_output.json").exists()


def test_a_refusal_is_told_apart_from_an_error():
    refused = {"error": {"code": 403, "message": "no", "metadata": {"error_type": "refusal"}}}
    assert stop_of(refused) == "refusal"
    assert stop_of(reply("content_filter", content=None)) == "refusal"
    assert stop_of({"error": {"code": 403, "message": "key limit", "metadata": {"limit_source": "x"}}}) == "error"
    assert send(lambda body: dict(refused), {})["latency_s"] >= 0


def test_settings_come_from_the_env_file(tmp_path, monkeypatch):
    for name in ("OPENROUTER_API_KEY", "OPENROUTER_MODEL"):
        monkeypatch.setenv(name, "")
    env = tmp_path / ".env"
    env.write_text("OPENROUTER_MODEL=\nOPENROUTER_API_KEY=\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        load_setting("OPENROUTER_API_KEY", env)
    env.write_text('OPENROUTER_MODEL=vendor/model-1.5\nOPENROUTER_API_KEY="fake-value"\n', encoding="utf-8")
    load_setting("OPENROUTER_API_KEY", env)
    assert os.environ["OPENROUTER_API_KEY"] == "fake-value"
    assert load_model(env) == "vendor/model-1.5"


def test_a_value_that_is_not_a_model_is_refused_without_echoing_it(monkeypatch):
    monkeypatch.setenv("OPENROUTER_MODEL", "sk-or-v1-fake")
    with pytest.raises(SystemExit) as stopped:
        load_model()
    assert "sk-or" not in str(stopped.value)
