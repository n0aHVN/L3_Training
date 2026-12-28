"""The runtime reads runtime.json. Plan mode offers only read tools; execute mode adds an approved write."""
import json
import sys
from pathlib import Path

from agent import run_agent
from api import make_call, model_name

# The runtime settings come from runtime.json.
ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "runtime.json").read_text(encoding="utf-8"))
# The small broken project and the task.
PROJECT = {
    "total.py": "def total(items):\n    result = 0\n    for x in items:\n        result = x\n    return result\n",
    "test_total.py": "from total import total\n\ndef test_total():\n    assert total([1, 2, 3]) == 6\n",
}
TASK = "Test test_total đang fail: assert 3 == 6."
# Every tool that exists: description and parameters.
SCHEMA = {
    "list_files": ("List the project files.", {}),
    "read_file": ("Read one project file.", {"path": {"type": "string"}}),
    "write_file": ("Replace the content of one source file.", {"path": {"type": "string"},
                                                             "content": {"type": "string"}}),
}


# Offer the model only the tools of this mode.
def tools_for(mode: str) -> list:
    return [{"name": n, "description": SCHEMA[n][0],
             "input_schema": {"type": "object", "properties": SCHEMA[n][1], "required": list(SCHEMA[n][1]),
                              "additionalProperties": False}} for n in CONFIG["modes"][mode]["tools"]]


# Return a tool runner that enforces the permissions.
def make_run_tool(mode: str, files: dict, approve):
    """The mode is checked again here: not offering a tool is not the same as refusing it."""
    def run(name, args):
        # Check 1: the tool is allowed in this mode.
        if name not in CONFIG["modes"][mode]["tools"]:
            raise PermissionError(f"{name} is not allowed in {mode} mode")
        if name == "list_files":
            return ", ".join(files)
        # Check 2: the file exists. Reading needs no more checks.
        path = args["path"]
        if path not in files:
            raise ValueError(f"unknown file {path}")
        if name == "read_file":
            return files[path]
        # Check 3: only source files may be written.
        if not path.endswith(".py") or path.startswith("test_"):
            raise PermissionError("only source files may be written, never tests")
        # Check 4: the write must be approved.
        if not approve(path, args["content"]):
            raise PermissionError("a person did not approve this write")
        files[path] = args["content"]
        return "written"

    return run


# Ask the person at the terminal. --scripted stands in for them and says so in the log.
def ask_person(question: str, scripted: bool, events: list, **details) -> bool:
    if scripted:
        answer, by = True, "scripted approver"
    elif sys.stdin.isatty():
        print(*details.values(), sep="\n")
        answer, by = input(f"{question} (y/n) ").strip().lower() == "y", "person at the terminal"
    else:
        answer, by = False, "nobody to ask"  # no person means no
    events.append({"event": "approval", "question": question, "approved": answer, "by": by, **details})
    return answer


# Run plan mode first, then execute mode.
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    runs, call, files = ROOT / "runs", make_call(), dict(PROJECT)
    runs.mkdir(exist_ok=True)
    scripted, model, events = "--scripted" in sys.argv, model_name(), []

    def approve(path, content):
        return ask_person(f"Cho ghi {path}?", scripted, events, path=path, content=content)

    plan = ""
    # The plan text of the first run is handed to the second run.
    for mode in ("plan", "execute"):
        events = [{"event": "start", "model": model, "mode": mode, "tools": CONFIG["modes"][mode]["tools"]}]
        # Execute starts only after the plan is approved.
        if mode == "execute" and not ask_person("Duyệt kế hoạch này?", scripted, events, plan=plan):
            (runs / "execute.jsonl").write_text(
                "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
            print("plan not approved: nothing was changed")
            return
        task = (f"{TASK} Tìm nguyên nhân và nêu kế hoạch sửa. Chưa được sửa." if mode == "plan"
                else f"{TASK} Kế hoạch đã được duyệt, làm đúng kế hoạch này:\n{plan}")
        result = run_agent(call, model, task, tools_for(mode), make_run_tool(mode, files, approve),
                           system=CONFIG["system_prompt"], max_output=600, log=events.append, **CONFIG["limits"])
        plan = result["text"]
        (runs / f"{mode}.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
        print(mode, result["status"], result["tokens"], "| changed:", files != PROJECT, "|", plan[:150])
    # Final check: run the changed function.
    scope: dict = {"__builtins__": {"sum": sum}}  # the model wrote this file: no imports, no other builtins
    exec(files["total.py"], scope)
    print("test passes after execute:", scope["total"]([1, 2, 3]) == 6)


if __name__ == "__main__":
    main()
