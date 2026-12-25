import importlib.util
from pathlib import Path

from g1.validate import TRIAGE_SCHEMA, needs_human, record_errors

spec = importlib.util.spec_from_file_location("request_07", Path(__file__).with_name("request.py"))
request = importlib.util.module_from_spec(spec)
spec.loader.exec_module(request)

TEXT = "Web cart: the icon is off centre."
OK = {"id": "r", "status": "ok", "category": "ui", "severity": "S3", "component": "web/cart",
      "evidence_quote": "the icon is off centre", "confidence": 0.9}


def objects(schema):
    if isinstance(schema, dict):
        if schema.get("type") == "object":
            yield schema
        for v in schema.values():
            yield from objects(v)


def test_every_object_is_closed_and_all_fields_required():
    for o in objects(TRIAGE_SCHEMA):
        assert o["additionalProperties"] is False
        assert set(o["required"]) == set(o["properties"])


def test_escape_hatch_and_strict_flag():
    item = TRIAGE_SCHEMA["properties"]["results"]["items"]["properties"]
    assert "cannot_extract" in item["status"]["enum"]
    assert request.strict_tool_request("p", "v/m")["tools"][0]["function"]["strict"] is True
    format_ = request.structured_output_request("p", "v/m")["response_format"]
    assert format_["type"] == "json_schema" and format_["json_schema"]["strict"] is True


def test_code_still_checks_ranges_and_business_rules():
    assert record_errors(OK, TEXT) == []
    assert record_errors(OK | {"confidence": 1.4}, TEXT)
    assert record_errors(OK | {"category": None}, TEXT)
    assert record_errors(OK | {"status": "cannot_extract"}, TEXT)
    assert needs_human(OK | {"confidence": 0.5})
