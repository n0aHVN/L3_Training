"""Real runs on one small task (a red CI job). Each run tightens one limit and saves its log in runs/."""
import json
import sys
from pathlib import Path

from agent import run_agent
from api import make_call

# Settings: the model and the two versions of the task.
MODEL = "anthropic/claude-haiku-5.5"
TASK = "CI đang đỏ. Đọc ci.log, mở file lỗi, sửa bằng write_file rồi nói nguyên nhân trong một câu."
EXPLAIN_ONLY = "CI đang đỏ. Đọc ci.log, mở file lỗi rồi chỉ nói nguyên nhân, chưa sửa."
# The small broken project, kept in memory.
FILES = {
    "ci.log": "FAILED test_total.py::test_total - assert total([1, 2, 3]) == 6\nE  assert 3 == 6",
    "total.py": "def total(items):\n    result = 0\n    for x in items:\n        result = x\n    return result\n",
}
# The two tools offered to the model.
TOOLS = [{"name": "read_file", "description": "Read one file of the project: ci.log or a source file.",
          "input_schema": {"type": "object", "properties": {"path": {"type": "string"}},
                           "required": ["path"], "additionalProperties": False}},
         {"name": "write_file", "description": "Replace the whole content of one source file.",
          "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                           "required": ["path", "content"], "additionalProperties": False}}]
# One run per scenario. Each entry tightens one limit.
RUNS = {
    "normal": {},
    "gate_retry": {},  # asked only to explain: the check fails and the loop goes on
    "turn_limit": {"max_turns": 1},
    "token_limit": {"token_budget": 100},
    "time_limit": {"deadline_s": 1.5},
    "max_tokens": {"max_output": 5},
}


# Execute a tool call: any known file can be read, only total.py can be written.
def make_run_tool(files: dict):
    def run_tool(name, args):
        path = args.get("path")
        if path not in files:
            raise ValueError(f"unknown file; files: {', '.join(files)}")
        if name == "read_file":
            return files[path]
        if name == "write_file" and path == "total.py":
            files[path] = args["content"]
            return "written"
        raise PermissionError(f"{name} is not allowed on {path}")

    return run_tool


# Run the failing test again on the current file.
def run_test(files: dict) -> str | None:
    """The completion gate: the failing test again. None means it passes."""
    scope: dict = {"__builtins__": {"sum": sum}}  # the model may have written this file
    try:
        exec(files["total.py"], scope)
        got = scope["total"]([1, 2, 3])
    except Exception as error:
        return f"test_total lỗi {type(error).__name__}: {error}"
    return None if got == 6 else f"test_total vẫn fail: assert {got} == 6"


# Run every scenario with a fresh copy of the files and save its log.
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(__file__).resolve().parent / "runs"
    out.mkdir(exist_ok=True)
    call = make_call()
    for name, limits in RUNS.items():
        events = [{"event": "start", "model": MODEL, "limits": limits}]
        files = dict(FILES)
        task = EXPLAIN_ONLY if name == "gate_retry" else TASK
        result = run_agent(call, MODEL, task, TOOLS, make_run_tool(files), check=lambda: run_test(files),
                           log=events.append, **limits)
        (out / f"{name}.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events),
                                           encoding="utf-8", newline="\n")
        print(f"{name:12} {result['status']:24} turns={result['turns']} tokens={result['tokens']} "
              f"{result['seconds']}s  {result['text'][:160]!r}")
