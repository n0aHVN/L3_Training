"""One real run: parallel calls, one of which fails. Usage, from this folder: python live_parallel.py

Claude (through OpenRouter) asks, this host executes on the MCP server over stdio, and every result goes back.
The saved run is not repeated; delete runs/parallel.json to rerun.
"""
import asyncio
import json
from pathlib import Path

import host
from api import save_json
from claude_api import MODEL, make_claude_client, public
from tools import TOOLSETS, definitions
from transports import stdio_client

HERE = Path(__file__).resolve().parent
TASK = "What are the status and severity of BUG-101, BUG-104 and BUG-999? Look all three up at once."


async def record(client) -> dict:
    meta = []

    def checked(body):
        response = client(body)
        if "content" not in response:
            raise SystemExit(f"API error, nothing saved: {public(response)}")
        meta.append({k: response.get(k) for k in ("id", "model", "provider", "stop_reason")})
        return response

    async with stdio_client() as mcp_client:
        async def execute(name, args):
            result = await mcp_client.call_tool(name, args)
            return result.content[0].text, result.is_error

        result = await host.run(checked, MODEL, TASK, execute, definitions(TOOLSETS["read"], strict=True),
                                extra={"output_config": {"effort": "low"}})
    return {"model": MODEL, "task": TASK, "responses": meta, **result}


def main() -> None:
    saved = HERE / "runs" / "parallel.json"
    if not saved.exists():
        save_json(saved, asyncio.run(record(make_claude_client())))
    run = json.loads(saved.read_text(encoding="utf-8"))
    for message in run["messages"]:
        blocks = message["content"] if isinstance(message["content"], list) else [{"type": "text", "text": message["content"]}]
        for b in blocks:
            detail = b.get("text") or b.get("content") or json.dumps(b.get("input", ""))
            print(message["role"], b["type"], b.get("id") or b.get("tool_use_id") or "",
                  "is_error" if b.get("is_error") else "", str(detail)[:150])
    print("usage:", [(u or {}).get("cost") for u in run["usage"]])


if __name__ == "__main__":
    main()
