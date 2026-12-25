"""Schema check, business rules and bounded re-prompting (DoD items 3, 4 and 7)."""
import html
import json
import re
from pathlib import Path
from typing import Callable

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent

TRIAGE_SCHEMA = json.loads((ROOT / "data" / "triage.schema.json").read_text(encoding="utf-8"))
MAX_REPROMPTS = 2
REVIEW_BELOW = 0.7
SURFACES = {"web", "ios", "android", "api", "unknown"}


class OutputRejected(Exception):
    """The model output is not safe to use downstream."""


def check_schema(raw: str) -> list[dict]:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise OutputRejected(f"not valid JSON: {e}") from e
    error = next(Draft202012Validator(TRIAGE_SCHEMA).iter_errors(data), None)
    if error:
        raise OutputRejected(f"schema error at {error.json_path}: {error.message}")
    return data["results"]


def record_errors(row: dict, report_text: str) -> list[str]:
    """Rules that a JSON schema cannot guarantee."""
    errors = []
    fields = [row[k] for k in ("category", "severity", "component", "evidence_quote")]
    if not 0 <= row["confidence"] <= 1:
        errors.append("confidence outside 0..1")
    if row["status"] == "cannot_extract":
        if any(v is not None for v in fields):
            errors.append("cannot_extract with filled fields")
        return errors
    if any(v is None for v in fields):
        return errors + ["status ok with a null field"]
    quote = html.unescape(row["evidence_quote"])
    if not quote.strip() or quote not in report_text:
        errors.append("evidence_quote is not in the report")
    if re.search(r"https?://", quote + row["component"]):
        errors.append("link in output")
    if row["category"] == "security" and row["severity"] == "S3":
        errors.append("security bug cannot be S3")
    return errors


def needs_human(row: dict) -> list[str]:
    """Valid records that a person still has to confirm."""
    reasons = []
    if row["status"] == "cannot_extract":
        return ["cannot_extract"]
    if row["severity"] == "S1":
        reasons.append("S1 pages people")
    if row["confidence"] < REVIEW_BELOW:
        reasons.append("low confidence")
    if row["component"].split("/")[0].lower() not in SURFACES:
        reasons.append("unknown surface")
    return reasons


def validate_batch(raw: str, reports: dict[str, str]) -> list[dict]:
    rows = check_schema(raw)
    if [r["id"] for r in rows] != list(reports):
        raise OutputRejected("ids do not match the input reports")
    for row in rows:
        errors = record_errors(row, reports[row["id"]])
        if errors:
            raise OutputRejected(f"{row['id']}: {'; '.join(errors)}")
    return rows


def generate_validated(call_model: Callable[[str], str], prompt: str, reports: dict[str, str]) -> list[dict]:
    """Call the model; on invalid output re-prompt with the exact error, at most twice."""
    current = prompt
    for attempt in range(MAX_REPROMPTS + 1):
        raw = call_model(current)
        try:
            return validate_batch(raw, reports)
        except OutputRejected as e:
            last = e
            current = f"{prompt}\n<validation_error>{html.escape(str(e))}</validation_error>\nReturn a corrected JSON object."
    raise OutputRejected(f"failed after {MAX_REPROMPTS} re-prompts: {last}")
