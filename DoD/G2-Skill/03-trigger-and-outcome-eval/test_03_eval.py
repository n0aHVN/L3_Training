"""The evaluation, with a fake model: no key and no network."""
import json
from pathlib import Path

import evaluate

HERE = Path(__file__).parent
TRIGGERS = json.loads((HERE / "data" / "triggers.json").read_text(encoding="utf-8"))


def test_the_trigger_set_is_large_enough_and_balanced():
    assert len(TRIGGERS) >= 20 and len({t["id"] for t in TRIGGERS}) == len(TRIGGERS)
    assert sum(t["trigger"] for t in TRIGGERS) == len(TRIGGERS) / 2


def test_the_skill_does_not_contain_the_outcome_cases():
    skill = "".join(p.read_text(encoding="utf-8") for p in (HERE / "bug-report-triage").rglob("*.md"))
    assert not [c["id"] for c in evaluate.cases() if c["text"] in skill]


def perfect() -> str:
    return json.dumps({"results": [{"id": c["id"], **c["expected"]} for c in evaluate.cases()]})


class FakeModel:
    """Loads the skill for bug prompts only, and answers perfectly only after loading it."""

    def __init__(self):
        self.calls = 0

    def __call__(self, body):
        self.calls += 1
        system, user = body["messages"][0]["content"], body["messages"][1]["content"]
        wants = any(t["text"] == user and t["trigger"] for t in TRIGGERS) or user == evaluate.task()
        loaded = any(m["role"] == "tool" for m in body["messages"])
        if "tools" in body and wants and not loaded and "bug-report-triage" in system:
            message = {"tool_calls": [{"id": "1", "function": {"name": "load_skill",
                                                                "arguments": '{"name": "bug-report-triage"}'}}]}
        else:
            message = {"content": perfect() if loaded else "{}"}
        finish = "tool_calls" if "tool_calls" in message else "stop"
        return {"model": body["model"], "choices": [{"finish_reason": finish, "message": message}]}


def test_both_arms_are_scored_and_saved_runs_are_not_sent_again(tmp_path):
    model = FakeModel()
    results = evaluate.main(model, out=tmp_path, model="v/m")
    assert results["triggers"]["precision"] == results["triggers"]["recall"] == 1.0
    assert results["mean_exact_pct"] == {"baseline": 0.0, "with_skill": 100.0}
    sent = model.calls
    assert evaluate.main(model, out=tmp_path, model="v/m") == results
    assert model.calls == sent


def test_precision_and_recall_count_wrong_activations():
    rows = [{"id": "a", "trigger": True, "loaded": None}, {"id": "b", "trigger": False, "loaded": evaluate.SKILL},
            {"id": "c", "trigger": True, "loaded": evaluate.SKILL}]
    score = evaluate.score_triggers(rows)
    assert (score["precision"], score["recall"], score["passed"], score["wrong"]) == (0.5, 0.5, False, ["a", "b"])
