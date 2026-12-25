"""The published numbers can be recomputed from the saved responses without a model."""
import json
import shutil
from pathlib import Path

import evaluate

HERE = Path(__file__).parent


def test_the_saved_responses_give_the_published_numbers(tmp_path):
    shutil.copytree(HERE / "runs", tmp_path / "runs")

    def no_call(body):
        raise AssertionError("a saved response is missing")

    published = json.loads((HERE / "release-1.0.0.json").read_text(encoding="utf-8"))
    assert evaluate.main(no_call, out=tmp_path, model=published["model"]) == published
