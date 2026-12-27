"""Two tools that change the calendar, so that there is something to ask about and something to deny."""
import json

from jsonschema import Draft202012Validator

from tools import schema

WRITE_TOOLS = [
    {"name": "create_event", "scope": "calendar:write",
     "description": "Add an event to the calendar. Changes data: the user must approve it.",
     "input_schema": schema(["title", "date", "start"],
                            title={"type": "string", "minLength": 1, "maxLength": 100},
                            date={"type": "string", "pattern": r"^\d{4}-\d\d-\d\d$"},
                            start={"type": "string", "pattern": r"^\d\d:\d\d$"})},
    {"name": "delete_event", "scope": "calendar:delete",
     "description": "Delete a calendar event by id. Destructive.",
     "input_schema": schema(["id"], id={"type": "string", "pattern": "^calendar:[a-z0-9]+$"})},
]
BY_NAME = {t["name"]: t for t in WRITE_TOOLS}


def run(name: str, args, events: list) -> tuple[str, bool]:
    errors = list(Draft202012Validator(BY_NAME[name]["input_schema"]).iter_errors(args))
    if errors:
        return "Invalid call. " + "; ".join(e.message for e in errors), True
    if name == "create_event":
        event = {"id": f"calendar:e{len(events) + 1}", **args}
        events.append(event)
        return json.dumps({"created": event}, ensure_ascii=False), False
    for event in events:
        if event["id"] == args["id"]:
            events.remove(event)
            return json.dumps({"deleted": args["id"]}), False
    return f"No event has the id {args['id']}.", True
