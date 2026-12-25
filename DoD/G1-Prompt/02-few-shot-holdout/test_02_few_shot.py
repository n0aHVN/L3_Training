import json
import re
from pathlib import Path

import score
from dataset import load_jsonl

PROMPTS = Path(__file__).parent / "prompts"
CALL_LOG = Path(__file__).parent / "calls.jsonl"

V1 = (PROMPTS / "triage.v1.j2").read_text(encoding="utf-8")
V2 = (PROMPTS / "triage.v2.j2").read_text(encoding="utf-8")


def test_examples_are_the_only_change():
    assert re.sub(r"<examples>.*?</examples>\n\n", "", V2, flags=re.S) == V1


def test_examples_are_diverse():
    rows = [json.loads(x) for x in re.findall(r"^\{\"id\": \"e.*$", V2, re.M)]
    assert len(rows) == 5
    assert len({r["category"] for r in rows}) == 5
    assert {r["severity"] for r in rows} == {"S1", "S2", "S3", None}


def test_holdout_is_not_in_the_prompt():
    assert not [c["id"] for c in load_jsonl("triage_holdout.jsonl") if c["text"] in V2]


def test_all_triage_runs_used_the_same_holdout():
    calls = [json.loads(x) for x in CALL_LOG.read_text(encoding="utf-8").splitlines()]
    assert len({c["dataset_sha"] for c in calls if c["dataset"] == "triage_holdout.jsonl"}) == 1


def test_the_published_numbers_come_from_the_saved_outputs():
    saved = json.loads((Path(__file__).parent / "results.json").read_text(encoding="utf-8"))
    assert score.results() == saved
