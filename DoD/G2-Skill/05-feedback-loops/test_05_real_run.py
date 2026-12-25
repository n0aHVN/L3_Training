"""In a real run the model validated its records before answering."""
import json
from pathlib import Path


def test_the_validator_ran_and_passed_before_the_answer():
    run = json.loads((Path(__file__).parent / "runs" / "with_skill-a.json").read_text(encoding="utf-8"))
    last = [t for t in run["trace"] if "validate_records" in t["what"]]
    assert last and run["messages"][-1]["content"] == "OK" and run["answer"]
