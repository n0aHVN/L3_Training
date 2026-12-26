"""Start the server the way .mcp.json says (stdio) or over Streamable HTTP with test tokens."""
import contextlib
import json
import os
import secrets
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from mcp import StdioServerParameters
from mcp.client.client import Client
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

HERE = Path(__file__).resolve().parent


def configured(scopes: str | None = None) -> StdioServerParameters:
    """The command, arguments and environment from .mcp.json, with this Python."""
    entry = json.loads((HERE / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["issues"]
    env = dict(entry["env"])
    if scopes is not None:
        env["ISSUES_SCOPES"] = scopes
    command = sys.executable if entry["command"] == "python" else entry["command"]
    return StdioServerParameters(command=command, args=["-B", *entry["args"]], env=env, cwd=str(HERE))


def stdio_client(scopes: str | None = None) -> Client:
    return Client(configured(scopes))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def http_server():
    """A running HTTP server and three random tokens that exist only while it runs."""
    port = free_port()
    url = f"http://127.0.0.1:{port}/mcp"
    tokens = {name: secrets.token_urlsafe(24) for name in ("reader", "writer", "other_audience")}
    grants = {
        tokens["reader"]: {"client": "reader", "scopes": ["issues:read"], "resource": url},
        tokens["writer"]: {"client": "writer", "scopes": ["issues:read", "issues:write"], "resource": url},
        tokens["other_audience"]: {"client": "other", "scopes": ["issues:read", "issues:delete"],
                                   "resource": "https://billing.example.test/mcp"},
    }
    process = subprocess.Popen([sys.executable, "-B", "server.py", "--http", str(port)], cwd=HERE,
                               env={**os.environ, "ISSUES_TOKENS": json.dumps(grants)},
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
            time.sleep(0.1)
        yield url, tokens
    finally:
        process.terminate()
        process.wait(timeout=10)


def status_without_session(url: str, token: str | None) -> int:
    """The HTTP status of a bare tools/list request with this token."""
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=30) as reply:
            return reply.status
    except urllib.error.HTTPError as e:
        return e.code


def http_client(url: str, token: str) -> Client:
    return Client(streamable_http_client(url, http_client=create_mcp_http_client(
        headers={"Authorization": f"Bearer {token}"})))
