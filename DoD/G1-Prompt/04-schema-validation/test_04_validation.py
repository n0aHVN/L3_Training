import json

import pytest

from dataset import RUNS_DIR, load_jsonl
from validate import OutputRejected, generate_validated, validate_batch

REPORTS = {"r1": "Web cart: the icon is off centre."}
GOOD = json.dumps({"results": [{"id": "r1", "status": "ok", "category": "ui", "severity": "S3",
                               "component": "web/cart", "evidence_quote": "the icon is off centre", "confidence": 0.9}]})


class FakeModel:
    def __init__(self, *replies):
        self.replies, self.prompts = list(replies), []

    def __call__(self, prompt):
        self.prompts.append(prompt)
        return self.replies.pop(0)


def test_valid_output_is_used_after_one_call():
    model = FakeModel(GOOD)
    assert generate_validated(model, "P", REPORTS)[0]["component"] == "web/cart"
    assert len(model.prompts) == 1


def test_reprompt_contains_the_exact_error():
    model = FakeModel(GOOD.replace('"S3"', '"S9"'), GOOD)
    generate_validated(model, "P", REPORTS)
    assert "S9" in model.prompts[1] and model.prompts[1] != model.prompts[0]


def test_fails_visibly_after_two_reprompts():
    model = FakeModel("no", "no", "no", GOOD)
    tracker = []
    with pytest.raises(OutputRejected, match="after 2 re-prompts"):
        tracker.extend(generate_validated(model, "P", REPORTS))
    assert len(model.prompts) == 3 and tracker == []


def test_truncated_json_is_rejected():
    with pytest.raises(OutputRejected):
        generate_validated(FakeModel(*[GOOD[:60]] * 3), "P", REPORTS)


def test_missing_report_is_rejected():
    with pytest.raises(OutputRejected, match="ids do not match"):
        generate_validated(FakeModel(*['{"results": []}'] * 3), "P", REPORTS)


@pytest.mark.parametrize("run", ["triage-v1-a", "triage-v1-b", "triage-v2-a", "triage-v2-b"])
def test_real_model_outputs_pass_all_three_layers(run):
    reports = {c["id"]: c["text"] for c in load_jsonl("triage_holdout.jsonl")}
    raw = (RUNS_DIR / run / "output.txt").read_text(encoding="utf-8")
    assert len(validate_batch(raw, reports)) == len(reports)
