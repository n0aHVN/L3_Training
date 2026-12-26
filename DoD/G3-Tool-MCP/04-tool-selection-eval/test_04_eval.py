import json
import shutil
from pathlib import Path

import evaluate

HERE = Path(__file__).parent


def test_each_labelled_set_covers_every_offered_tool_and_no_tool():
    for split in evaluate.SETS:
        labels = [c["tool"] for c in evaluate.cases(split)]
        assert len(labels) >= 20 and set(labels) == {*evaluate.TOOLSETS["triage"], "none"}
    assert not {c["text"] for c in evaluate.cases("tune")} & {c["text"] for c in evaluate.cases("holdout")}
    for case in [*evaluate.cases("tune"), *evaluate.cases("holdout")]:
        schema = evaluate.BY_NAME.get(case["tool"], {}).get("input_schema", {"properties": {}})
        assert set(case.get("args", {})) <= set(schema["properties"])


def response(*calls):
    return {"choices": [{"message": {"tool_calls": [
        {"function": {"name": n, "arguments": json.dumps(a)}} for n, a in calls]}}]}


def test_wrong_tool_and_invalid_arguments_are_counted():
    rows = [({"id": "a", "tool": "issue_get", "args": {"id": "BUG-1"}}, response(("issue_get", {"id": "BUG-1"}))),
            ({"id": "b", "tool": "none"}, response(("issue_delete", {"id": "BUG-1"}))),
            ({"id": "c", "tool": "none"}, response())]
    result = evaluate.score(rows)
    assert (result["selection_accuracy"], result["argument_validity"]) == (0.667, 0.5)
    assert result["invalid_arguments"] == ["b"] and not result["passed"]


def test_the_saved_responses_give_the_published_numbers(tmp_path):
    shutil.copytree(HERE / "runs", tmp_path / "runs")

    def no_call(body):
        raise AssertionError("a saved response is missing")

    published = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    assert evaluate.main(no_call, out=tmp_path, model=published["model"]) == published


def test_the_second_model_gives_its_published_numbers_on_the_holdout(tmp_path):
    shutil.copytree(HERE / "haiku" / "runs", tmp_path / "runs")

    def no_call(body):
        raise AssertionError("a saved response is missing")

    published = json.loads((HERE / "haiku" / "results.json").read_text(encoding="utf-8"))
    assert evaluate.main(no_call, out=tmp_path, **evaluate.SECOND) == published
    assert published["passed"] and published["gate"] == "v2 on holdout"
