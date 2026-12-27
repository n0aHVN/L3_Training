"""PreToolUse hook: stop the agent from opening .env files. Exit code 2 blocks the call.

A guard against accidental reads, not a sandbox: a program that the agent runs can still
open the file itself. Keep secrets you cannot afford to lose outside the project.
"""
import fnmatch
import json
import re
import sys

# .env and .env.<name>, but not .env.example
ENV_FILE = re.compile(r"(?<![\w.-])\.env(?!\.example(?![\w-]))(?![\w-])", re.I)
# searches that walk into ignored or hidden files
WIDE_SEARCH = re.compile(
    r"\bgrep\b[^|;&\n]*\s(-[A-Za-z]*[rR][A-Za-z]*|--recursive)(?![\w-])"
    r"|\brg\b[^|;&\n]*\s(-[A-Za-z]*u[A-Za-z]*|--no-ignore[\w-]*)(?![\w-])"
)
# only these inputs name files; file contents and search patterns may mention .env freely
PATH_KEYS = {"file_path", "path", "notebook_path", "glob", "paths", "files", "url", "uri"}


def glob_hits(value: str) -> bool:
    name = re.split(r"[\\/]", value)[-1].lower()
    return any(c in name for c in "*?[") and fnmatch.fnmatch(".env", name)


def path_values(data, key=""):
    if isinstance(data, dict):
        for k, v in data.items():
            yield from path_values(v, k)
    elif isinstance(data, list):
        for v in data:
            yield from path_values(v, key)
    elif isinstance(data, str) and key in PATH_KEYS:
        yield key, data


def reason(tool_input: dict) -> str | None:
    command = tool_input.get("command")
    if isinstance(command, str):
        words = re.split(r"[\s'\"=<>|;&()]+", command)
        hidden_glob = any(re.split(r"[\\/]", w)[-1].startswith(".") and glob_hits(w) for w in words)
        if ENV_FILE.search(command) or hidden_glob:
            return "the command names a .env file"
        if WIDE_SEARCH.search(command):
            return "this recursive search would also read .env; use the Grep tool or git grep"
    for key, value in path_values(tool_input):
        if ENV_FILE.search(value) or (key == "glob" and glob_hits(value)):
            return f"'{key}' points at a .env file"
    return None


def main() -> None:
    call = json.loads(sys.stdin.buffer.read())
    why = reason(call.get("tool_input") or {})
    if why:
        print(f"Blocked: {why}. .env holds secrets and the agent must not open it.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
