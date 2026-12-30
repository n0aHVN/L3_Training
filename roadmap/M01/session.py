"""One agent session: its own process, its own git worktree, its own context, and only its own files to write."""
import json
import sys
from pathlib import Path

from agent import run_agent
from api import make_call, model_name

# Every task has exactly one output file. The file is what the session owns.
TASKS = {
    "tests": {"file": "test_price.py",
              "ask": "Write pytest tests for every function in price.py as it behaves now, including edge cases and "
                     "errors. Import only pytest and price."},
    "docs": {"file": "docs.md",
             "ask": "Write short user documentation of every function in price.py: parameters, defaults, return value "
                    "for every input, errors."},
    "review": {"file": "review.md",
               "ask": "Review price.py against STYLE.md. One line per broken rule, exactly in this form: "
                      "function_name | rule number | what is wrong. Do not list rules that are kept."},
}
READABLE = ["price.py", "STYLE.md"]
TEXT = {"type": "string"}


# Build one tool definition.
def tool(name, description, **properties):
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": properties, "required": list(properties),
                             "additionalProperties": False}}


# Run one session on the given tasks. It may write only the files of these tasks.
def run_session(call, model: str, tree: Path, names: list) -> tuple[dict, list]:
    owned, events = [TASKS[n]["file"] for n in names], []

    # Reading is shared; writing outside the owned files is refused by code.
    def run_tool(name, args):
        path = args["path"]
        if name == "read_file" and path in READABLE + owned:
            return (tree / path).read_text(encoding="utf-8")
        if name == "write_file" and path in owned:
            (tree / path).write_text(args["content"], encoding="utf-8")
            return "written"
        raise PermissionError(f"{name} {path} is not allowed; this session owns {', '.join(owned)}")

    # The session is done only when every owned file exists.
    def missing():
        left = [f for f in owned if not (tree / f).exists()]
        return f"missing files: {', '.join(left)}" if left else None

    tools = [tool("read_file", f"Read one file: {', '.join(READABLE)}.", path=TEXT),
             tool("write_file", f"Write one of your files: {', '.join(owned)}.", path=TEXT, content=TEXT)]
    task = "Do this work, then stop.\n" + "\n".join(f"- {TASKS[n]['file']}: {TASKS[n]['ask']}" for n in names)
    result = run_agent(call, model, task, tools, run_tool, max_turns=12, token_budget=40000, deadline_s=150,
                       max_output=3000, check=missing, log=events.append)
    return result, events


# Command line: python session.py <worktree> <log file> <task> [<task> ...]
if __name__ == "__main__":
    tree, log, names = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    model = model_name()
    result, events = run_session(make_call(), model, tree, names)
    events.insert(0, {"event": "start", "model": model, "tasks": names, "owns": [TASKS[n]["file"] for n in names]})
    log.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
