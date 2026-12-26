"""Checks for P02. No model call: everything is scored again from the saved answers."""
import hashlib
import json
import re
from pathlib import Path

import evaluate
import mockapp

HERE = Path(__file__).resolve().parent
EXAMPLE = re.compile(r"<example>\n(.*?)\n</example>", re.S)


def tag(block: str, name: str) -> str:
    return re.search(rf"<{name}>\n?(.*?)\n?</{name}>", block, re.S).group(1)


def examples(version: str) -> list[tuple[dict, str]]:
    out = []
    for block in EXAMPLE.findall(mockapp.load_prompt(version)["system"]):
        email = {name: mockapp.unescape(tag(block, name)) for name in ("from", "subject", "body")}
        out.append((email, tag(block, "output")))
    return out


def test_v1_is_the_prompt_of_the_mock_project():
    assert evaluate.prompt_hash("v1").startswith("2714ae6fa6b1")  # in its baseline report


def test_new_versions_only_add_three_to_five_examples():
    base = mockapp.load_prompt("v1")
    for version, count in (("v2", 4), ("v3", 5)):
        prompt = mockapp.load_prompt(version)
        assert len(examples(version)) == count
        assert prompt["user"] == base["user"] and prompt["schema"] == base["schema"]
        assert prompt["system"].startswith(base["system"].rstrip("\n"))


def test_every_example_has_the_exact_output_format():
    schema = mockapp.load_prompt("v1")["schema"]
    for version in ("v2", "v3"):
        for email, output in examples(version):
            step, errors, record = mockapp.validate(output, schema, email)
            assert step is None, errors
            assert list(record) == schema["required"]  # same fields in the same order
            assert list(record["meeting"]) == schema["properties"]["meeting"]["required"]
        labels = {json.loads(output)["priority"] for _, output in examples(version)}
        assert labels >= {"high", "normal", "low", "unknown"}  # not all examples alike


def test_sets_are_fixed_and_apart():
    frozen = {"tuning": "757d6a9376144a6907e6c9ec72634eaf5e8bdb1b6b466125a6e5360ae8e1c17f",
              "holdout": "74842c6957f595bfe49a65686f00731facd753b174db660e6cf9070b90922175"}
    for name, digest in frozen.items():
        text = (HERE / "data" / f"{name}.json").read_text(encoding="utf-8")
        assert hashlib.sha256(text.encode("utf-8")).hexdigest() == digest
    bodies = {name: {c["input"]["body"] for c in evaluate.cases(name)} for name in frozen}
    assert not bodies["tuning"] & bodies["holdout"]
    shown = {email["body"] for version in ("v2", "v3") for email, _ in examples(version)}
    assert not shown & (bodies["tuning"] | bodies["holdout"])


def test_saved_scores_are_what_the_saved_answers_give():
    stored = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    again = evaluate.summary()
    for total in again.values():
        total["cost"] = round(total["cost"], 6)
    assert again == stored


def test_gate_of_the_module_on_the_holdout():
    result = evaluate.summary()
    old, new = result["v1 holdout"], result["v3 holdout"]
    assert new["first_valid"] / new["answers"] >= 0.9
    assert new["first_passed"] / new["answers"] > old["first_passed"] / old["answers"]


def test_validator_rejects_what_the_app_rejects():
    schema = mockapp.load_prompt("v1")["schema"]
    email, output = examples("v3")[2]
    record = json.loads(output)
    record["evidence_quote"] = "a sentence the email does not have"
    assert mockapp.validate(json.dumps(record), schema, email)[0] == "RULES"
    record["extra"] = 1
    assert mockapp.validate(json.dumps(record), schema, email)[0] == "SCHEMA"
    assert mockapp.validate("not json", schema, email)[0] == "JSON"
