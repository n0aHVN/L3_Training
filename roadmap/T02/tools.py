"""Three read tools for the Mock Project. The host validates every call against the schema before running it.

run() returns (content, is_error). An error says what was wrong and what to do next, so the model can fix the call.
"""
import json

from jsonschema import Draft202012Validator

from store import EMAILS, EVENTS


def schema(required: list, **properties) -> dict:
    return {"type": "object", "additionalProperties": False, "required": required, "properties": properties}


TOOLS = [
    {"name": "search_emails",
     "description": "Find emails whose sender, subject or body contains a word or phrase. Returns id, sender and "
                    "subject, not the body. Use it first when you do not have an email id.",
     "input_schema": schema(["query"],
                            query={"type": "string", "minLength": 1, "maxLength": 100,
                                   "description": "One word or short phrase, for example a name"},
                            limit={"type": "integer", "minimum": 1, "maximum": 10, "description": "Default 5"})},
    {"name": "get_email",
     "description": "Read one email in full by its id. Get ids from search_emails; never invent one.",
     "input_schema": schema(["id"], id={"type": "string", "pattern": "^gmail:[a-z0-9]+$",
                                        "description": "For example gmail:a1"})},
    {"name": "list_events",
     "description": "List the calendar events of one day, earliest first.",
     "input_schema": schema(["date"], date={"type": "string", "pattern": r"^\d{4}-\d\d-\d\d$",
                                            "description": "YYYY-MM-DD"})},
]
BY_NAME = {t["name"]: t for t in TOOLS}


def definitions() -> list[dict]:
    """The shape a chat completions API takes."""
    return [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                              "parameters": t["input_schema"]}} for t in TOOLS]


def validate(name: str, args) -> list[str]:
    if name not in BY_NAME:
        return [f"unknown tool {name}; the tools are {', '.join(BY_NAME)}"]
    errors = Draft202012Validator(BY_NAME[name]["input_schema"]).iter_errors(args)
    return [f"{'.'.join(map(str, e.path)) or 'input'}: {e.message}" for e in errors]


def run(name: str, args) -> tuple[str, bool]:
    problems = validate(name, args)
    if problems:
        return "Invalid call. " + "; ".join(problems), True
    if name == "search_emails":
        query = args["query"].lower()
        found = [{k: m[k] for k in ("id", "from", "subject")} for m in EMAILS
                 if query in f"{m['from']} {m['subject']} {m['body']}".lower()]
        return json.dumps({"total": len(found), "emails": found[:args.get("limit", 5)]}, ensure_ascii=False), False
    if name == "get_email":
        for mail in EMAILS:
            if mail["id"] == args["id"]:
                return json.dumps(mail, ensure_ascii=False), False
        return f"No email has the id {args['id']}. Call search_emails to get real ids.", True
    events = sorted((e for e in EVENTS if e["date"] == args["date"]), key=lambda e: e["start"])
    return json.dumps({"date": args["date"], "events": events}, ensure_ascii=False), False
