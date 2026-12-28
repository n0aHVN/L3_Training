"""Real runs on one small task (a red CI job). Each run tightens one limit and saves its log in runs/."""
import json
import sys
from pathlib import Path

from agent import run_agent
from api import make_call, model_name

# Settings: the model and the two versions of the task.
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
    "time_limit": {"deadline_s": 0.2},
    "max_tokens": {"max_output": 5},
    "no_progress": {"max_turns": 8},  # asked to read the same file again and again
    "fix_rounds": {"max_turns": 12, "token_budget": 20000},  # a check that can never pass
}
TALK = "Vì sao total([1, 2, 3]) có thể trả về 3? Trả lời một câu."
REPEAT = "Đọc ci.log bằng read_file. Sau đó đọc lại đúng file đó thêm bốn lần nữa để chắc chắn. Chưa sửa gì."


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
# The escalate-to-human path: one line per run that the loop could not finish alone.
def ask_person(result: dict) -> None:
    record = {"needs": "a person", "status": result["status"], "detail": result["text"][:300]}
    with (Path(__file__).resolve().parent / "runs" / "escalations.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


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
    call, model = make_call(), model_name()
    (out / "escalations.jsonl").unlink(missing_ok=True)
    for name, limits in RUNS.items():
        events = [{"event": "start", "model": model, "limits": limits}]
        files = dict(FILES)
        task = {"gate_retry": EXPLAIN_ONLY, "no_progress": REPEAT, "fix_rounds": TALK}.get(name, TASK)
        tools = [] if name == "fix_rounds" else TOOLS  # no tools: the model can only answer again
        # "fix_rounds" uses a check that always fails, to show that the loop gives up after three rounds.
        check = (lambda: "test_total vẫn fail (cổng giả lập, không bao giờ đạt)") if name == "fix_rounds" else (
            lambda: run_test(files))
        result = run_agent(call, model, task, tools, make_run_tool(files), check=check,
                           log=events.append, escalate=ask_person, **limits)
        (out / f"{name}.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events),
                                           encoding="utf-8", newline="\n")
        print(f"{name:12} {result['status']:24} turns={result['turns']} tokens={result['tokens']} "
              f"{result['seconds']}s  {result['text'][:160]!r}")
