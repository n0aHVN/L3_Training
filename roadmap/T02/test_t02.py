import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import client  # noqa: E402


def test_the_client_uses_tools_resource_and_prompt():
    lines = asyncio.run(client.session())
    assert "Tools:     search_emails, get_email, list_events" in lines
    assert "Resources: mock://mailbox/guide" in lines
    assert "Prompts:   day_brief" in lines
    assert lines[-2].startswith('Call list_events {"date": "2026-12-28"} -> is_error=False')
    assert "is_error=True" in lines[-1]
    saved = (ROOT / "runs" / "client_output.txt").read_text(encoding="utf-8")
    assert saved == "\n".join(lines) + "\n"


def test_the_raw_protocol_negotiates_capabilities():
    replies = {row["server"]["id"]: row["server"]["result"] for row in client.raw() if "server" in row}
    assert set(replies[1]["capabilities"]) == {"tools", "resources", "prompts"}
    assert [t["name"] for t in replies[2]["tools"]] == ["search_emails", "get_email", "list_events"]
    assert replies[5]["isError"] is False and replies[6]["isError"] is True
