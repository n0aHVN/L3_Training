"""Claude Messages API request bodies for machine-read output. Builds them only; sends nothing."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from g1.render import render
from g1.validate import TRIAGE_SCHEMA


def base(prompt: str) -> dict:
    return {"model": "claude-sonnet-5-6", "max_tokens": 16000, "messages": [{"role": "user", "content": prompt}]}


def structured_output_request(prompt: str) -> dict:
    return base(prompt) | {
        "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": TRIAGE_SCHEMA}}
    }


def strict_tool_request(prompt: str) -> dict:
    tool = {
        "name": "record_triage",
        "description": "Save the triage records. Use status cannot_extract when a report does not say what went wrong.",
        "strict": True,
        "input_schema": TRIAGE_SCHEMA,
    }
    return base(prompt) | {"tools": [tool], "tool_choice": {"type": "auto"}}


if __name__ == "__main__":
    text, _ = render("triage", 2, reports=[{"id": "r1", "text": "Web cart: the icon is off centre."}])
    print(json.dumps(structured_output_request(text), indent=2))
