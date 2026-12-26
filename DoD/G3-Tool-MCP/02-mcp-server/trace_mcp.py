"""Record both transports. Usage: python trace_mcp.py

stdio: raw JSON-RPC 2.0 lines typed by hand, so the protocol itself is visible.
HTTP: the SDK client with a bearer token. Tokens are never written to a file.
"""
import asyncio
import json
import subprocess
from pathlib import Path

from transports import configured, http_client, http_server, status_without_session

HERE = Path(__file__).resolve().parent
REQUESTS = [
    {"method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                                        "clientInfo": {"name": "hand-written-client", "version": "1.0"}}},
    {"method": "notifications/initialized"},
    {"method": "tools/list"},
    {"method": "resources/list"},
    {"method": "prompts/list"},
    {"method": "tools/call", "params": {"name": "issue_get", "arguments": {"id": "BUG-101"}}},
    {"method": "tools/call", "params": {"name": "issue_delete",
                                        "arguments": {"id": "BUG-101", "idempotency_key": "delete-101-a"}}},
]


def stdio_trace() -> list[dict]:
    params = configured()
    process = subprocess.Popen([params.command, *params.args], cwd=params.cwd, env={**__import__("os").environ, **params.env},
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               text=True, encoding="utf-8")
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


async def http_trace() -> dict:
    with http_server() as (url, tokens):
        result = {"no_token_status": status_without_session(url, None),
                  "wrong_audience_status": status_without_session(url, tokens["other_audience"])}
        async with http_client(url, tokens["reader"]) as client:
            listed = await client.list_tools()
            found = await client.call_tool("issue_search", {"severity": "S1", "limit": 2})
            result |= {"protocol_version": client.protocol_version,
                       "reader_sees_tools": [t.name for t in listed.tools],
                       "search_result": json.loads(found.content[0].text)}
    return result


def main() -> None:
    (HERE / "runs").mkdir(exist_ok=True)
    stdio = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in stdio_trace())
    (HERE / "runs" / "stdio_jsonrpc.jsonl").write_text(stdio, encoding="utf-8", newline="\n")
    http = asyncio.run(http_trace())
    (HERE / "runs" / "http.json").write_text(json.dumps(http, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(stdio[:3000])
    print(json.dumps(http, indent=2))


if __name__ == "__main__":
    main()
