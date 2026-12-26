import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

from demo_errors import record
from tools import TOOLS, is_write, without_unsupported

HERE = Path(__file__).parent


def test_names_descriptions_and_typed_inputs():
    for tool in TOOLS:
        assert re.fullmatch(r"issue_[a-z_]+", tool["name"])
        assert len(re.findall(r"\. |\.$", tool["description"])) >= 2
        schema = tool["input_schema"]
        Draft202012Validator.check_schema(schema)
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) <= set(schema["properties"])
        for field, prop in schema["properties"].items():
            assert prop.get("type") and prop.get("description"), (tool["name"], field)


def test_every_write_requires_an_idempotency_key():
    for tool in TOOLS:
        assert ("idempotency_key" in tool["input_schema"]["required"]) == is_write(tool["name"])


def test_the_strict_form_drops_numeric_limits_only():
    schema = TOOLS[0]["input_schema"]
    strict = without_unsupported(schema)
    assert "maximum" not in json.dumps(strict) and schema["properties"]["limit"]["maximum"] == 20
    assert strict["properties"].keys() == schema["properties"].keys()


def test_every_mistake_gets_an_error_that_says_what_to_do():
    rows = record()
    assert all(r["is_error"] for r in rows)
    text = {r["case"]: r["message"] for r in rows}
    assert "BUG-104" in text["wrong id format"] and "issue_search" in text["unknown id"]
    assert "'S1', 'S2', 'S3'" in text["value outside the enum"] and "1 to 20" in text["page too large"]
    assert "idempotency_key" in text["missing idempotency key"]
    assert rows == json.loads((HERE / "runs" / "errors.json").read_text(encoding="utf-8"))
