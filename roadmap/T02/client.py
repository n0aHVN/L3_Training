"""Call the server two ways and keep what happened. python client.py

1. The SDK client over stdio: discovers and uses tools, the resource and the prompt.
2. Raw JSON-RPC 2.0 lines typed by hand, so the protocol and the capability negotiation are visible.
"""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

from mcp import StdioServerParameters
from mcp.client.client import Client

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")

SERVER = StdioServerParameters(command=sys.executable, args=["-B", "server.py"], cwd=str(ROOT))
REQUESTS = [
    {"method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                                        "clientInfo": {"name": "hand-written-client", "version": "1.0"}}},
    {"method": "notifications/initialized"},
    {"method": "tools/list"},
    {"method": "resources/list"},
    {"method": "prompts/list"},
    {"method": "tools/call", "params": {"name": "list_events", "arguments": {"date": "2026-12-28"}}},
    {"method": "tools/call", "params": {"name": "list_events", "arguments": {"date": "28/12"}}},
]


async def session() -> list[str]:
    lines = []
    async with Client(SERVER) as client:
        lines.append(f"Connected over stdio, protocol {client.protocol_version}")
        lines.append("Tools:     " + ", ".join(t.name for t in (await client.list_tools()).tools))
        lines.append("Resources: " + ", ".join(str(r.uri) for r in (await client.list_resources()).resources))
        lines.append("Prompts:   " + ", ".join(p.name for p in (await client.list_prompts()).prompts))
        guide = await client.read_resource("mock://mailbox/guide")
        lines.append("Resource read: " + guide.contents[0].text.replace("\n", " ")[:80] + "...")
        prompt = await client.get_prompt("day_brief", {"date": "2026-12-28"})
        lines.append("Prompt day_brief: " + prompt.messages[0].content.text)
        for name, args in (("search_emails", {"query": "Lan"}), ("list_events", {"date": "2026-12-28"}),
                           ("list_events", {"date": "28/12"})):
            result = await client.call_tool(name, args)
            lines.append(f"Call {name} {json.dumps(args)} -> is_error={result.is_error}: {result.content[0].text}")
    return lines


def raw() -> list[dict]:
    process = subprocess.Popen([SERVER.command, *SERVER.args], cwd=ROOT, stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    trace, number = [], 0
    try:
        for request in REQUESTS:
            message = {"jsonrpc": "2.0", **request}
            if not request["method"].startswith("notifications/"):
                number += 1
                message = {"jsonrpc": "2.0", "id": number, **request}
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            trace.append({"client": message})
            if "id" in message:
                trace.append({"server": json.loads(process.stdout.readline())})
    finally:
        process.stdin.close()
        process.wait(timeout=10)
    return trace


if __name__ == "__main__":
    lines = asyncio.run(session())
    (ROOT / "runs").mkdir(exist_ok=True)
    (ROOT / "runs" / "client_output.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (ROOT / "runs" / "stdio_jsonrpc.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in raw()), encoding="utf-8", newline="\n")
    print("\n".join(lines))
