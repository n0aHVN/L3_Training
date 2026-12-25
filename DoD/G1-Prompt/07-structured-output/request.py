"""OpenRouter chat completion bodies for machine-read output. Builds them only; sends nothing."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from g1.render import render
from g1.validate import TRIAGE_SCHEMA


def base(prompt: str, model: str) -> dict:
    return {
        "model": model,
        "max_tokens": 16000,
        "messages": [{"role": "user", "content": prompt}],
        # Route only to providers that honour every parameter below, instead of dropping one silently.
        "provider": {"require_parameters": True},
    }


def structured_output_request(prompt: str, model: str) -> dict:
    schema = {"name": "triage", "strict": True, "schema": TRIAGE_SCHEMA}
    return base(prompt, model) | {"response_format": {"type": "json_schema", "json_schema": schema}}


def strict_tool_request(prompt: str, model: str) -> dict:
    tool = {
        "type": "function",
        "function": {
            "name": "record_triage",
            "description": "Save the triage records. Use status cannot_extract when a report does not say what went wrong.",
            "strict": True,
            "parameters": TRIAGE_SCHEMA,
        },
    }
    # The prompt asks for JSON text, so name the tool and force it: with "auto" the model answered in text.
    system = {"role": "system", "content": "Deliver the records by calling the record_triage tool once, not as text."}
    body = base(prompt, model)
    forced = {"type": "function", "function": {"name": "record_triage"}}
    return body | {"messages": [system, *body["messages"]], "tools": [tool], "tool_choice": forced}


if __name__ == "__main__":
    text, _ = render("triage", 2, reports=[{"id": "r1", "text": "Web cart: the icon is off centre."}])
    print(json.dumps(structured_output_request(text, "vendor/model"), indent=2))
