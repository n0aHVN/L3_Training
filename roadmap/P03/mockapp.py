"""The parts of the Mock Project's email analysis that decide whether an answer is accepted, ported from Java.

PromptTemplate.java (render), OutputValidator.java (JSON, schema, rules) and EmailRules.java (business rules).
"""
import json
import re
import unicodedata
from datetime import date, datetime, time
from pathlib import Path

import jsonschema

HERE = Path(__file__).resolve().parent
ZONES = set((HERE / "zones.txt").read_text(encoding="utf-8").split())  # Java ZoneId.getAvailableZoneIds()
UNKNOWN = "unknown"
MEETING_FIELDS = ("title", "date", "start_time", "end_time", "time_zone")


def load_prompt(version: str) -> dict:
    folder = HERE / "prompts" / version
    return {"system": (folder / "system.md").read_text(encoding="utf-8"),
            "user": (folder / "user.md").read_text(encoding="utf-8"),
            "schema": json.loads((folder / "schema.json").read_text(encoding="utf-8"))}


def escape(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def unescape(value: str) -> str:
    return value.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def variables(email: dict) -> dict:
    stamp, zone = re.fullmatch(r"(.+?)\[(.+)\]", email["received_at"]).groups()
    moment = datetime.fromisoformat(stamp)
    return {"received_at": moment.strftime("%Y-%m-%d %H:%M (%A)"), "time_zone": zone, "from": email["from"],
            "subject": email["subject"], "body": email["body"]}


def render(prompt: dict, email: dict) -> list[dict]:
    """Fill the user message in one pass. Values are escaped, so they cannot open or close a tag."""
    values = variables(email)
    used = set()

    def fill(match):
        used.add(match.group(1))
        return escape(values[match.group(1)])  # a missing variable raises KeyError

    user = re.sub(r"\{\{(\w+)}}", fill, prompt["user"])
    if used != set(values):
        raise ValueError(f"unexpected prompt variables: {set(values) - used}")
    return [{"role": "system", "content": prompt["system"]}, {"role": "user", "content": user}]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def _empty(meeting: dict) -> bool:
    return not meeting["announced"] and all(meeting[f] == UNKNOWN for f in MEETING_FIELDS)


def rules(analysis: dict, email: dict) -> list[str]:
    """The broken business rules of an answer that already follows the schema."""
    meeting = analysis["meeting"]
    if analysis["status"] != "ok":
        values = [analysis[f] for f in ("evidence_quote", "reason", "priority", "summary", "action")]
        if all(v == UNKNOWN for v in values) and _empty(meeting):
            return []
        return ["status is cannot_extract, so every other value must be unknown and announced must be false"]
    errors = []
    for field in ("reason", "priority", "summary", "action"):
        if not analysis[field].strip():
            errors.append(f"{field} is empty")
        if analysis[field] == UNKNOWN:
            errors.append(f"{field} cannot be unknown when status is ok")
    wanted = _normalize(analysis["evidence_quote"])
    texts = [_normalize(email["subject"]), _normalize(email["body"])]
    if not wanted or not any(wanted in t or unescape(wanted) in t for t in texts):
        errors.append("evidence_quote is not an exact quote from the subject or body")
    if not meeting["announced"]:
        if not _empty(meeting):
            errors.append("meeting.announced is false, so the other meeting fields must be unknown")
        return errors
    if not meeting["title"].strip():
        errors.append("meeting.title is empty")
    if meeting["date"] != UNKNOWN:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meeting["date"]):
                raise ValueError
            date.fromisoformat(meeting["date"])
        except ValueError:
            errors.append("meeting.date is not a real date in the form YYYY-MM-DD")
    clock = {}
    for field in ("start_time", "end_time"):
        if meeting[field] != UNKNOWN:
            try:
                if not re.fullmatch(r"\d{2}:\d{2}", meeting[field]):
                    raise ValueError
                clock[field] = time.fromisoformat(meeting[field])
            except ValueError:
                errors.append(f"meeting.{field} is not a real time in the form HH:MM")
    if len(clock) == 2 and not clock["end_time"] > clock["start_time"]:
        errors.append("meeting.end_time must be after meeting.start_time")
    if meeting["time_zone"] != UNKNOWN:
        if meeting["time_zone"] not in ZONES:
            errors.append("meeting.time_zone is not a known IANA time zone")
    elif meeting["start_time"] != UNKNOWN or meeting["end_time"] != UNKNOWN:
        errors.append("meeting.time_zone must be given when the meeting has a time")
    return errors


def validate(output: str, schema: dict, email: dict) -> tuple[str | None, list[str], dict | None]:
    """(failed step, errors, record). The step is None only when every check passed."""
    try:
        record = json.loads(output)
    except ValueError:
        return "JSON", ["The answer is not one valid JSON object"], None
    errors = [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(record)]
    if errors:
        return "SCHEMA", errors, None
    errors = rules(record, email)
    return ("RULES", errors, None) if errors else (None, [], record)


def correction(errors: list[str]) -> str:
    """The message of CheckedCall.java: the one retry an invalid answer gets."""
    return ("A program checked your answer and found these errors:\n- " + "\n- ".join(errors)
            + "\nReturn the whole corrected JSON object. The rules and the data have not changed.")
