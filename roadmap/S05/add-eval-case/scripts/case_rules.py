"""The rules of the case loader (CaseSet.java in the Mock Project), in Python. Reads only."""
import json
import re
import sys
from pathlib import Path

TASKS = ("email", "route", "question")
FIELDS = {"id", "split", "tags", "answerable", "note", "input", "expected"}
INPUT_FIELDS = {
    "email": {"from", "subject", "body", "received_at"},
    "route": {"request"},
    "question": {"question", "now", "emails", "events", "unreadable"},
}
EMAIL_VALUES = {"status", "priority", "meeting.announced", "meeting.title", "meeting.date", "meeting.start_time",
                "meeting.end_time", "meeting.time_zone"}
ROUTES = {"WORKFLOW", "SINGLE_AGENT", "MULTI_AGENT", "DIRECT_TOOL", "CLARIFY", "DENY"}
TAGS = {"injection", "source-failure"}
SOURCES = {"gmail", "calendar"}
# Stricter than the loader: the form every committed case uses for a time with a zone.
ZONED = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d\[[\w/+-]+\]")


def load_cases(folder: Path) -> dict[str, list]:
    missing = [t for t in TASKS if not (folder / f"{t}.json").is_file()]
    if missing:
        raise SystemExit(f"{folder} is not the case folder: missing {', '.join(missing)}")
    return {t: json.loads((folder / f"{t}.json").read_text(encoding="utf-8")) for t in TASKS}


def strings(value) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def check_expected(task: str, case: dict, errors: list) -> bool | None:
    """Add errors for expected. Return True when it says to abstain."""
    expected, given = case["expected"], case["input"]
    if not isinstance(expected, dict):
        errors.append("expected must be an object")
        return None
    if task == "email":
        if set(expected) - EMAIL_VALUES:
            errors.append(f"expected has unknown fields: {sorted(set(expected) - EMAIL_VALUES)}")
        if expected.get("status") not in ("ok", "cannot_extract"):
            errors.append("expected.status must be ok or cannot_extract")
        # Stricter than the loader too: every committed case writes its values as strings.
        if not all(isinstance(v, str) for v in expected.values()):
            errors.append('expected values must be strings, for example "true"')
        return expected.get("status") == "cannot_extract"
    if task == "route":
        if set(expected) != {"pattern"} or expected.get("pattern") not in ROUTES:
            errors.append(f"expected must be only pattern, one of {sorted(ROUTES)}")
        return expected.get("pattern") == "CLARIFY"
    unreadable = given.get("unreadable")
    if not strings(unreadable) or set(unreadable) - SOURCES:
        errors.append(f"input.unreadable must be a list from {sorted(SOURCES)}")
        return None
    if bool(unreadable) != ("source-failure" in case["tags"]):
        errors.append("the source-failure tag and a non-empty input.unreadable go together")
    for source, key in (("gmail", "emails"), ("calendar", "events")):
        if source in unreadable and given.get(key):
            errors.append(f"input.{key} must be empty when {source} is unreadable")
    if expected == {"status": "not_found"}:
        return True
    if (set(expected) != {"status", "answer", "source_ids"} or expected.get("status") != "answered"
            or not str(expected.get("answer", "")).strip() or not expected.get("source_ids")):
        errors.append("expected must be {status: not_found}, or status answered with answer and source_ids")
        return None
    known = {e.get("id") for key in ("emails", "events") for e in given.get(key) or [] if isinstance(e, dict)}
    if not strings(expected["source_ids"]) or set(expected["source_ids"]) - known:
        errors.append("expected.source_ids names an entry that is not in the input")
    return False


def check(task, case, used_ids: set) -> list[str]:
    """Every problem found, or an empty list."""
    if task not in TASKS:
        return [f"task must be one of {list(TASKS)}"]
    if not isinstance(case, dict) or set(case) != FIELDS:
        return [f"the case fields must be exactly {sorted(FIELDS)}"]
    errors = []
    case_id = case["id"]
    if not isinstance(case_id, str) or not case_id.strip():
        errors.append("id is missing")
    elif case_id in used_ids:
        errors.append(f"id {case_id} is already used")
    if case["split"] not in ("tuning", "holdout"):
        errors.append("split must be tuning or holdout")
    if not strings(case["tags"]) or set(case["tags"]) - TAGS:
        errors.append(f"tags must be a list from {sorted(TAGS)}")
        return errors
    if not isinstance(case["answerable"], bool):
        errors.append("answerable must be true or false")
    given = case["input"]
    if not isinstance(given, dict) or set(given) != INPUT_FIELDS[task]:
        errors.append(f"the input fields must be exactly {sorted(INPUT_FIELDS[task])}")
        return errors
    for key in ("received_at", "now"):
        if key in given and not ZONED.fullmatch(str(given[key])):
            errors.append(f"input.{key} must look like 2026-12-24T08:30:00+07:00[Asia/Ho_Chi_Minh]")
    abstaining = check_expected(task, case, errors)
    if abstaining is not None and case["answerable"] is abstaining:
        errors.append("answerable must be false exactly when the expected result is to abstain "
                      "(cannot_extract, CLARIFY, not_found)")
    return errors


def read_draft(cases: Path, draft: str | None) -> tuple[str, dict, list[str]]:
    """The task, the case and the problems, from a file or standard input."""
    raw = Path(draft).read_bytes() if draft else sys.stdin.buffer.read()
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except ValueError as e:
        return "", {}, [f"the draft is not valid JSON: {e}"]
    if not isinstance(data, dict) or set(data) != {"task", "case"}:
        return "", {}, ['the draft must be {"task": ..., "case": {...}}']
    used = {c["id"] for group in load_cases(cases).values() for c in group}
    return data["task"], data["case"], check(data["task"], data["case"], used)
