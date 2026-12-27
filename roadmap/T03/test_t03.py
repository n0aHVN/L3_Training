import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from host import Gate  # noqa: E402
from run_denied import Server  # noqa: E402

PERMISSIONS = json.loads((ROOT / "permissions.json").read_text(encoding="utf-8"))


def gate(approve=lambda name, args: False, reply="ok", secrets=()):
    sent = []
    made = Gate(PERMISSIONS, lambda name, args: (sent.append(name) or reply, False), list(secrets), approve)
    return made, sent


def test_deny_never_reaches_the_server_even_if_the_user_would_approve():
    made, sent = gate(approve=lambda name, args: True)
    content, is_error = made.execute("delete_event", {"id": "calendar:e1"})
    assert is_error and "Denied" in content and sent == []


def test_ask_needs_a_yes():
    made, sent = gate()
    assert made.execute("create_event", {})[1] and sent == []
    made, sent = gate(approve=lambda name, args: True)
    assert not made.execute("create_event", {})[1] and sent == ["create_event"]


def test_allow_runs_and_anything_unlisted_is_denied():
    made, sent = gate()
    assert not made.execute("list_events", {})[1]
    assert made.execute("send_email", {})[1] and sent == ["list_events"]


def test_a_secret_in_a_result_is_redacted():
    made, _ = gate(reply="backend said: bad token mock_tok_abc", secrets=["mock_tok_abc"])
    content, _ = made.execute("list_events", {})
    assert "mock_tok_abc" not in content and "[redacted]" in content


def test_the_server_refuses_without_the_scope_and_never_returns_the_token():
    server = Server("mock_tok_only_for_this_test", PERMISSIONS["server_scopes"])
    try:
        refused = server.call("delete_event", {"id": "calendar:e1"})
        listed = server.call("list_events", {"date": "2026-12-28"})
        definitions = json.dumps(server.definitions())
    finally:
        server.close()
    assert refused == ("Refused by the server: delete_event needs the scope calendar:delete. Do not retry.", True)
    assert not listed[1] and "calendar:e1" in listed[0]
    assert "mock_tok_" not in refused[0] + listed[0] + definitions


def test_claude_code_rules_match_the_host_rules():
    rules = json.loads((ROOT / "claude-settings.example.json").read_text(encoding="utf-8"))["permissions"]
    for level in ("allow", "ask", "deny"):
        assert rules[level] == [f"mcp__mock-mail__{name}" for name in PERMISSIONS[level]]


def test_saved_traces_show_the_refusals_and_hold_no_credential():
    traces = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "runs").glob("*.json")}
    for text in traces.values():
        assert "mock_tok_" not in text and "sk-or-" not in text and "Bearer " not in text
    delete = json.loads(traces["model-delete"])["audit"]
    assert {"tool": "delete_event", "rule": "deny", "sent_to_server": False, "is_error": True} in delete
    create = json.loads(traces["model-create"])["audit"]
    assert {"tool": "create_event", "rule": "ask", "sent_to_server": False, "is_error": True} in create
    assert json.loads(traces["server-refusal"])["is_error"]
    assert json.loads(traces["token-check"])["files_containing_this_runs_token"] == []
