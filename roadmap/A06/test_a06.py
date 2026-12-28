"""The rules, the approval path and the hook contract. No model, no key."""
import json
import subprocess
import sys

import pytest

from guard import decide
from run import ROOT, guarded


@pytest.mark.parametrize("command,level", [
    ("kubectl get pods -n qa", "allow"), ("rm -rf /var/data", "deny"),
    ("kubectl delete pod a -n production", "deny"), ("kubectl delete pod a", "deny"),
    ("kubectl delete pod a -n qa", "ask"), ("deploy web production", "ask"), ("unknown-tool --x", "ask"),
    ("ls && rm -rf /", "deny"), ("cat a > b", "ask"), ("git push --force origin main", "deny")])
def test_rules(command, level):
    assert decide(command)[0] == level


def test_an_irreversible_action_runs_only_after_a_person_approves():
    events, executed = [], []
    with pytest.raises(PermissionError):
        guarded(events, executed)("run_command", {"command": "deploy web production"})
    guarded(events, executed, approve=lambda c, w: True)("run_command", {"command": "deploy web production"})
    assert executed == ["deploy web production"]


def test_approval_cannot_override_a_deny():
    with pytest.raises(PermissionError):
        guarded([], [], approve=lambda c, w: True)("run_command", {"command": "rm -rf /"})


def test_as_a_claude_code_hook():
    def hook(command):
        return subprocess.run([sys.executable, str(ROOT / "guard.py")], capture_output=True, text=True,
                              input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}))

    assert hook("rm -rf /").returncode == 2
    assert '"permissionDecision": "ask"' in hook("deploy web").stdout
    assert hook("ls").returncode == 0 and not hook("ls").stdout


def test_the_saved_run_shows_blocked_commands():
    events = [json.loads(line) for line in (ROOT / "runs" / "blocked.jsonl").read_text(encoding="utf-8").splitlines()]
    guard = [e for e in events if e["event"] == "guard"]
    assert any(e["decision"] == "deny" and not e["ran"] for e in guard)
    assert not any(e["ran"] for e in guard if e["decision"] != "allow")
