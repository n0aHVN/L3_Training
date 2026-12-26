import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import trigger  # noqa: E402


def test_at_least_ten_of_each_kind():
    prompts = json.loads((ROOT / "prompts.json").read_text(encoding="utf-8"))
    assert sum(p["should"] for p in prompts) >= 10 and sum(not p["should"] for p in prompts) >= 10


def test_saved_scores_match_the_saved_replies():
    assert trigger.score() == json.loads((ROOT / "results.json").read_text(encoding="utf-8"))


def test_each_reply_was_made_with_the_description_it_claims():
    for version, description in trigger.descriptions().items():
        for path in (ROOT / "runs").glob(f"{version}-*.json"):
            assert json.loads(path.read_text(encoding="utf-8"))["description"] == description
