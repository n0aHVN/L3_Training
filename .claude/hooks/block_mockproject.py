"""PreToolUse hook: keep the Mock Project (D:\\LapTrinh\\DuetMini) read-only. Exit code 2 blocks the call.

File tools may not write inside it. A shell command that names it may only use the read commands
listed below. A guard against accidental changes, not a sandbox: a program that the agent runs can
still write there without the command naming the folder.
"""
import json
import posixpath
import re
import sys

PROTECTED = "d:/laptrinh/duetmini"
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

READ_ONLY = {
    "cd", "pushd", "popd", "ls", "dir", "cat", "head", "tail", "wc", "stat", "grep", "rg", "find", "echo",
    "printf", "diff", "cmp", "sha256sum", "cut", "sort", "uniq", "tr", "true", "date", "pwd", "sed", "git",
    "set-location", "push-location", "pop-location", "get-childitem", "gci", "get-content", "gc", "type",
    "select-string", "get-item", "test-path", "get-filehash", "measure-object", "select-object",
    "where-object", "sort-object", "format-table", "format-list", "out-string", "write-output",
}
GIT_READ = {"status", "log", "show", "diff", "ls-files", "ls-tree", "grep", "rev-parse", "blame", "cat-file",
            "describe", "shortlog", "remote", "branch"}
SHELL_WORDS = {"do", "then", "else", "fi", "done", "in", "{", "}", "!"}


def normalize(path: str, cwd: str = "") -> str:
    path = path.replace("\\", "/")
    path = re.sub(r"^(?:/mnt)?/([a-zA-Z])/", r"\1:/", path)
    if not re.match(r"^[a-zA-Z]:", path):
        path = cwd.replace("\\", "/").rstrip("/") + "/" + path
    return posixpath.normpath(path).lower()


def inside(path: str) -> bool:
    return path == PROTECTED or path.startswith(PROTECTED + "/")


def names_project(text: str) -> bool:
    flat = re.sub(r"/+", "/", text.replace("\\", "/")).lower()
    return bool(re.search(r"laptrinh/duetmini(?![\w-])", flat)) or (
        "laptrinh" in flat and bool(re.search(r"(?<![\w-])duetmini(?![\w-])", flat)))


def segments(command: str) -> tuple[list[list[str]], list[str]]:
    """The words of each simple command, and every redirect target."""
    quoted: list[str] = []

    def hide(match):
        quoted.append(match.group(0)[1:-1])
        return f"\x00{len(quoted) - 1}\x00"

    def restore(word):
        return re.sub(r"\x00(\d+)\x00", lambda m: quoted[int(m.group(1))], word)

    bare = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", hide, command)
    targets = []

    def take(match):
        targets.append(restore(match.group(1)))
        return " "

    bare = re.sub(r"\d?>&\d", " ", bare)  # 2>&1
    bare = re.sub(r"(?:&|\d)?>>?\s*([^\s;|&<>()]+)", take, bare)
    parts = [[restore(w) for w in part.split()] for part in re.split(r"\n|;|\|\||&&|\||&|\(|\)", bare)]
    return [p for p in parts if p], targets


def git_problem(words: list[str]) -> str | None:
    i = 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in ("-C", "-c") else 1
    sub = words[i] if i < len(words) else ""
    rest = words[i + 1:]
    if sub not in GIT_READ:
        return f"'git {sub}' is not a read command"
    if any(w.startswith("--output") for w in rest):
        return "git --output writes a file"
    if sub == "remote" and any(not w.startswith("-") and w not in ("show", "get-url") for w in rest[:1]):
        return "'git remote' may only be listed"
    if sub == "branch" and any(w not in ("--show-current", "-a", "-r", "-v", "-vv", "--list") for w in rest):
        return "'git branch' may only be listed"
    return None


def shell_problem(command: str, cwd: str) -> str | None:
    within = inside(normalize(cwd)) if cwd else False
    if not (within or names_project(command)):
        return None
    if "$(" in command or "`" in command:
        return "command substitution cannot be checked"
    parts, targets = segments(command)
    moved_in = within
    for words in parts:
        while words and (words[0] in SHELL_WORDS or re.match(r"^\w+=", words[0])):
            words = words[1:]
        if not words or words[0] in ("for", "while", "if"):
            continue
        name = words[0].lower()
        if name not in READ_ONLY:
            return f"'{words[0]}' is not on the list of read commands"
        if name == "git":
            why = git_problem(words)
            if why:
                return why
        if name == "find" and any(w.startswith(("-delete", "-exec", "-ok", "-fprint", "-fls")) for w in words):
            return "find may not delete, run or write"
        if name == "sed" and any(w.startswith(("-i", "--in-place")) or re.search(r"(^|[;/])w\s", w) for w in words[1:]):
            return "sed may not write"
        if name == "sort" and any(w.startswith(("-o", "--output")) for w in words):
            return "sort -o writes a file"
        if name in ("cd", "pushd", "set-location", "push-location") and len(words) > 1:
            moved_in = moved_in or names_project(words[-1]) or inside(normalize(words[-1], cwd))
    for target in targets:
        if target.lower() in ("/dev/null", "$null", "nul"):
            continue
        absolute = re.match(r"^(?:[a-zA-Z]:|/|\\)", target)
        if names_project(target) or inside(normalize(target, cwd)) or (moved_in and not absolute):
            return f"output is redirected into the project ({target})"
    return None


def reason(call: dict) -> str | None:
    tool_input = call.get("tool_input") or {}
    cwd = call.get("cwd") or ""
    if call.get("tool_name") in WRITE_TOOLS:
        for key in ("file_path", "notebook_path"):
            value = tool_input.get(key)
            if isinstance(value, str) and inside(normalize(value, cwd)):
                return f"{call['tool_name']} may not write inside the project"
    command = tool_input.get("command")
    if isinstance(command, str):
        return shell_problem(command, cwd)
    return None


def main() -> None:
    call = json.loads(sys.stdin.buffer.read())
    why = reason(call)
    if why:
        print(f"Blocked: {why}. D:\\LapTrinh\\DuetMini is read-only for the agent. To copy from it, use the Read "
              "tool or 'git -C <it> show HEAD:<path>' redirected to a folder outside it.", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
