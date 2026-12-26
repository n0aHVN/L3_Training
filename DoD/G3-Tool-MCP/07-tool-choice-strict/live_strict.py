"""tool_choice and strict tools on a model that rejects forced tool choice. Usage: python live_strict.py

Saved requests are not sent again; delete runs/ to rerun.
"""
import json
from pathlib import Path

from api import save_json
from claude_api import MODEL, make_claude_client, public
from tools import BY_NAME, TOOLSETS, definitions

HERE = Path(__file__).resolve().parent
TASK = "Find the open S1 bugs in web/checkout, two per page."


def request(tool_choice: dict, tools: list | None = None, task: str = TASK) -> dict:
    return {"model": MODEL, "max_tokens": 2000, "output_config": {"effort": "low"},
            "tools": tools or definitions(TOOLSETS["triage"], strict=True), "tool_choice": tool_choice,
            "messages": [{"role": "user", "content": task}]}


def requests() -> dict[str, dict]:
    # The probe keeps "maximum" in a strict schema. It is only rejected if strict really reaches the model's API.
    probe = [{"name": "issue_search", "description": BY_NAME["issue_search"]["description"],
              "input_schema": BY_NAME["issue_search"]["input_schema"], "strict": True}]
    return {"forced_tool": request({"type": "tool", "name": "issue_search"}),
            "forced_any": request({"type": "any"}),
            "strict_probe": request({"type": "auto"}, tools=probe),
            "auto_strict": request({"type": "auto"}),
            "none": request({"type": "none"})}


# These two must succeed; the others are kept whatever the API answers.
MUST_SUCCEED = ("auto_strict", "none")


def main(client=None) -> None:
    for name, body in requests().items():
        saved = HERE / "runs" / f"{name}.json"
        if not saved.exists():
            client = client or make_claude_client()
            response = client(body)
            if name in MUST_SUCCEED and "content" not in response:
                raise SystemExit(f"API error on {name}, nothing saved: {public(response)}")
            save_json(saved, {"request": body, "response": public(response)})
        response = json.loads(saved.read_text(encoding="utf-8"))["response"]
        calls = [(b["name"], b["input"]) for b in response.get("content", []) if b["type"] == "tool_use"]
        print(f"{name}: HTTP {response['http_status']} stop={response.get('stop_reason')} calls={calls} "
              f"error={str((response.get('error') or {}).get('message'))[:200]} cost={(response.get('usage') or {}).get('cost')}")


if __name__ == "__main__":
    main()
