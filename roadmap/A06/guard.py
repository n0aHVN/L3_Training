"""A PreToolUse guard for shell commands: deny, ask a person, or allow. Code decides, not the prompt.

Used two ways: decide() inside our loop, and `python guard.py` as a Claude Code PreToolUse hook.
"""
import json
import re
import subprocess
import sys

# The rules as (decision, pattern, reason).
ORDER = {"allow": 0, "ask": 1, "deny": 2}  # when several rules match, the strictest wins
RULES = [
    ("deny", r"^rm\s+(-\S*r\S*f|-\S*f\S*r)", "recursive forced delete"),
    ("deny", r"^kubectl\s+delete\b(?!.*(-n|--namespace)[ =]qa\b)", "kubectl delete outside the qa namespace"),
    ("deny", r"^git\s+push\b.*(--force\b|\s-f\b)", "force push rewrites shared history"),
    ("ask", r"^kubectl\s+delete\b", "deletion cannot be undone"),
    ("ask", r"^(deploy|terraform\s+apply|git\s+push)\b", "changes something outside this machine"),
    ("ask", r"\b(drop|truncate)\s+table\b|^send_email\b", "cannot be undone"),
    ("allow", r"^(ls|cat|pwd|git\s+(status|diff|log)|kubectl\s+get)\b", "read only"),
    ("allow", r"^pytest(\s+-q)?$", "runs the tests"),
]


# Decide one command: the strictest matching rule, or ask when none matches.
def decide_one(command: str) -> tuple[str, str]:
    hits = [(level, why) for level, pattern, why in RULES if re.search(pattern, command, re.IGNORECASE)]
    if not hits:
        return "ask", "not on the allow list"
    return max(hits, key=lambda h: ORDER[h[0]])


# Decide a whole command line.
def decide(command: str) -> tuple[str, str]:
    """Every part of a chained command is checked on its own."""
    parts = [p.strip() for p in re.split(r"&&|\|\||[;|\n]", command) if p.strip()]
    results = [decide_one(p) for p in parts] or [("ask", "empty command")]
    if re.search(r"\$\(|`|>", command):
        results.append(("ask", "substitution or redirection hides what runs"))
    return max(results, key=lambda r: ORDER[r[0]])


# Entry point when this file runs as a Claude Code hook.
# Completion gate as a Stop hook: the session may not finish while the tests fail.
def stop_hook(payload: dict) -> int:
    if payload.get("stop_hook_active"):  # already sent back once: do not block forever
        return 0
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=payload.get("cwd") or ".", capture_output=True, text=True, timeout=120)
    if done.returncode in (0, 5):  # 5: there are no tests
        return 0
    print(f"Tests fail, finish them first:\n{done.stdout[-500:]}", file=sys.stderr)
    return 2


def hook(payload: dict) -> int:
    """Claude Code contract: exit 2 blocks the call; a JSON decision can ask the person."""
    if payload.get("hook_event_name") == "Stop":
        return stop_hook(payload)
    level, why = decide(payload.get("tool_input", {}).get("command", ""))
    if level == "deny":
        print(f"Blocked by guard.py: {why}", file=sys.stderr)
        return 2
    if level == "ask":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                                 "permissionDecisionReason": why}}))
    return 0


# The hook reads its input from stdin.
if __name__ == "__main__":
    sys.exit(hook(json.load(sys.stdin)))
