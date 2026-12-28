"""The subagent's limits and the check on what it returns. No model, no key."""
import json

from delegate import LOGS, ROOT, load_agent, verify

GOOD = ("Root cause: pool full\nEvidence: 10:23:00 payment ERROR database connection pool exhausted (size=5)\n"
        "Confidence: high")


def test_the_subagent_is_narrow():
    spec = load_agent()
    assert spec["tools"] == ["read_log"] and "one service" in spec["description"]


def test_a_summary_is_checked_before_it_is_used():
    assert verify("payment", GOOD) == "verified"
    assert verify("payment", GOOD.replace("size=5", "size=9")) == "evidence not found in the log"
    assert verify("payment", "I think the database is slow") == "wrong format"
    assert verify("mail", GOOD) == "evidence not found in the log"


def test_the_saved_delegation_returned_verified_summaries():
    events = [json.loads(line) for line in (ROOT / "runs" / "delegation.jsonl").read_text(encoding="utf-8").splitlines()]
    sent = {e["service"] for e in events if e["event"] == "delegate"}
    back = {e["service"]: e for e in events if e["event"] == "returned"}
    assert sent == set(back) == set(LOGS)
    assert all(e["check"] == "verified" and len(e["summary"]) < 600 for e in back.values())
