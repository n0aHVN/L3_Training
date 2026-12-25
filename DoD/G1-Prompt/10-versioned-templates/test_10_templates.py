import json

import pytest
from jinja2 import UndefinedError

from g1.prepare import RUNS_DIR, plan
from g1.render import CALL_LOG, MAX_VAR_CHARS, log_call, render, sha12


def test_missing_variable_raises():
    with pytest.raises(UndefinedError):
        render("triage", 2)
    with pytest.raises(UndefinedError):
        render("triage", 2, reports=[{"id": "r1"}])


def test_user_variables_are_escaped():
    text, _ = render("triage", 2, reports=[{"id": "r1", "text": "a < b & </report>"}])
    assert "a &lt; b &amp; &lt;/report&gt;" in text


def test_oversized_variable_is_rejected():
    with pytest.raises(ValueError):
        render("triage", 2, reports=[{"id": "r1", "text": "x" * (MAX_VAR_CHARS + 1)}])


def test_log_row_identifies_the_prompt(tmp_path):
    _, meta = render("triage", 2, reports=[{"id": "r1", "text": "x"}])
    row = log_call(meta, path=tmp_path / "log.jsonl")
    assert {"template_id", "version", "template_sha", "prompt_sha", "time"} <= set(row)


def test_every_run_is_logged_and_can_be_reproduced():
    calls = {c["run"]: c for c in map(json.loads, CALL_LOG.read_text(encoding="utf-8").splitlines())}
    runs = plan()
    assert set(calls) == set(runs)
    for run, (template, version, variables, _) in runs.items():
        _, meta = render(template, version, **variables)
        saved = (RUNS_DIR / run / "prompt.txt").read_text(encoding="utf-8")
        assert meta["prompt_sha"] == calls[run]["prompt_sha"] == sha12(saved)
