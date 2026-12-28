"""A typed plan in state.json. A run is cut off in the middle, and a fresh context resumes from the file."""
import json
import shutil
import sys
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from agent import run_agent
from api import make_call, model_name

# Settings: the rename to do, and the original files of the small demo project.
ROOT = Path(__file__).resolve().parent
OLD, NEW = "tinh_tong", "total"
MAX_REPLANS = 2
PROJECT = {
    "math_utils.py": "def tinh_tong(items):\n    return sum(items)\n",
    "cart.py": "from math_utils import tinh_tong\n\ndef cart_total(prices):\n    return tinh_tong(prices)\n",
    "report.py": "from math_utils import tinh_tong\n\ndef report(rows):\n    return f'Tổng: {tinh_tong(rows)}'\n",
    "test_math.py": "from math_utils import tinh_tong\n\ndef test_sum():\n    assert tinh_tong([1, 2]) == 3\n",
}
# The first message to the model. "Call save_plan first" is only asked here; the code does not force it.
TASK = (f"Đổi tên hàm {OLD} thành {NEW} trong cả project. Project gồm: {', '.join(PROJECT)}. "
        "Việc đầu tiên: gọi save_plan với mỗi file là một bước. "
        "Lưu kế hoạch xong thì làm ngay tất cả các bước, không dừng lại hỏi. Mỗi lượt chỉ gọi một tool. "
        "Sửa xong file nào thì gọi finish_step cho file đó rồi mới sang file khác.")
# Added for the recovery demo only: it makes the first check fail, so the plan has to be changed.
TRY_EARLY = " Riêng file đầu tiên: trước khi đọc và sửa, gọi finish_step cho file đó một lần."


# One step of the plan. done_when is a check that code can run; the model cannot mark a step done by itself.
@dataclass
class Step:
    file: str
    done_when: dict
    status: str = "todo"  # todo | done | blocked
    replans: int = 0
    note: str = ""


# Run the done_when check of a step on the file content. None means it is met.
def unmet(done_when: dict, text: str) -> str | None:
    if done_when["not_contains"] in text:
        return f"file still contains {done_when['not_contains']}"
    if done_when["contains"] not in text:
        return f"file does not contain {done_when['contains']}"
    return None


# Build one tool definition (name, description, input schema) in the format the API expects.
def tool(name, description, **properties):
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": properties, "required": list(properties),
                             "additionalProperties": False}}


# The four tools the model can call.
TEXT = {"type": "string"}
TOOLS = [
    tool("save_plan", "Save the plan: one step per file to change.", files={"type": "array", "items": TEXT}),
    tool("read_file", "Read one project file.", path=TEXT),
    tool("write_file", "Replace the whole content of one project file.", path=TEXT, content=TEXT),
    tool("finish_step", "Mark one file of the plan as done. Code checks the file first.", file=TEXT),
]


class Interrupted(BaseException):
    """Stands for a crash or a closed laptop. Not an Exception, so the loop cannot swallow it."""


class Workspace:
    def __init__(self, work: Path, stop_after: int | None = None, crash_before_save: str | None = None):
        self.work, self.state_file = work, work / "state.json"
        self.stop_after, self.crash_before_save = stop_after, crash_before_save

    # Read the plan and progress from state.json; with no file yet, start with an empty plan.
    def state(self) -> dict:
        if self.state_file.exists():
            return json.loads(self.state_file.read_text(encoding="utf-8"))
        return {"goal": f"rename {OLD} to {NEW}", "run_id": "", "steps": [], "replans": []}

    # Write the checkpoint. A temporary file is renamed over the old one, so a crash never leaves half a file.
    def save(self, state: dict) -> None:
        part = self.state_file.with_suffix(".tmp")
        part.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        part.replace(self.state_file)

    # The side effect that must happen once per step: one line in CHANGELOG.md, marked with the key.
    def log_change(self, key: str, path: str) -> bool:
        changelog = self.work / "CHANGELOG.md"
        old = changelog.read_text(encoding="utf-8") if changelog.exists() else ""
        if f"[{key}]" in old:
            return False  # already done by an earlier run: do not repeat it
        changelog.write_text(old + f"[{key}] {OLD} -> {NEW} in {path}\n", encoding="utf-8")
        return True

    # A failed check changes the plan: note why, move the step to the end, give up after two replans.
    def replan(self, state: dict, step: dict, reason: str) -> str:
        step["replans"] += 1
        step["note"] = reason
        state["replans"].append({"file": step["file"], "reason": reason, "attempt": step["replans"]})
        state["steps"].remove(step)
        state["steps"].append(step)
        if step["replans"] > MAX_REPLANS:
            step["status"] = "blocked"
            return "step is blocked and needs a person"
        return "plan updated: this step moved to the end; fix the file, then call finish_step again"

    # run_agent() calls this each time the model asks for a tool; name and args come from the model.
    def run_tool(self, name: str, args: dict) -> str:
        state = self.state()
        # Save the plan only once: a second plan would reset the finished steps.
        # Only file names that exist in PROJECT are kept. run_id is made here and reused by every resume.
        if name == "save_plan":
            if state["steps"]:
                raise ValueError("a plan already exists")
            files = [f for f in dict.fromkeys(args["files"]) if f in PROJECT]
            if not files:
                raise ValueError(f"no known file; files: {', '.join(PROJECT)}")
            state["run_id"] = uuid.uuid4().hex[:8]
            state["steps"] = [asdict(Step(f, {"not_contains": OLD, "contains": NEW})) for f in files]
            self.save(state)
            return "saved"
        # read_file and write_file send "path", finish_step sends "file". Unknown files are refused.
        path = args.get("path") or args.get("file")
        if path not in PROJECT:
            raise ValueError(f"unknown file; files: {', '.join(PROJECT)}")
        if name == "read_file":
            return (self.work / path).read_text(encoding="utf-8")
        step = next((s for s in state["steps"] if s["file"] == path), None)
        # Idempotency key: run id + step. A step that is done is never written again.
        key = f"{state['run_id']}:{path}"
        if name == "write_file":
            if step and step["status"] == "done":
                return f"skipped: step {key} is already done"
            (self.work / path).write_text(args["content"], encoding="utf-8")
            return "written"
        if name == "finish_step":
            if step is None:
                raise ValueError(f"{path} is not in the plan; call save_plan first")
            if step["status"] != "todo":
                return f"skipped: step {key} is {step['status']}"
            problem = unmet(step["done_when"], (self.work / path).read_text(encoding="utf-8"))
            if problem:
                advice = self.replan(state, step, problem)
                self.save(state)
                raise ValueError(f"done_when not met: {problem}. {advice}")
            added = self.log_change(key, path)
            # Simulated crash between the side effect and the checkpoint: the worst moment to stop.
            if path == self.crash_before_save:
                raise Interrupted
            step["status"] = "done"
            self.save(state)
            # Simulated crash after the checkpoint: cut the run off after stop_after finished steps.
            if sum(s["status"] == "done" for s in state["steps"]) == self.stop_after:
                raise Interrupted
            return "done" if added else f"done; changelog line {key} was already there, not added again"
        raise ValueError(f"unknown tool {name}")

    # Completion gate: the model may say it is finished, but every step of the plan must be done.
    def unfinished(self) -> str | None:
        steps = self.state()["steps"]
        if not steps:
            return "chưa có kế hoạch, hãy gọi save_plan"
        left = [s["file"] for s in steps if s["status"] != "done"]
        return f"còn bước chưa xong: {', '.join(left)}" if left else None


def resume_task(state: dict) -> str:
    """A fresh context gets only the goal and the saved state, not the old conversation."""
    return (f"Làm tiếp việc đang dở. Đây là state đã lưu: {json.dumps(state, ensure_ascii=False)}. "
            f"Các file trong project: {', '.join(PROJECT)}. Không gọi save_plan, chỉ làm các bước còn todo, "
            "theo thứ tự trong state. Mỗi lượt chỉ gọi một tool. "
            "Sửa xong file nào thì gọi finish_step cho file đó.")


# Write the original files into an empty folder.
def reset(work: Path) -> None:
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    for name, content in PROJECT.items():
        (work / name).write_text(content, encoding="utf-8")


# One run in a new context. It gets TASK when there is no plan yet, and the saved state when there is one.
def one_run(call, model: str, label: str, space: Workspace, extra_task: str = "") -> None:
    events = []
    task = resume_task(space.state()) if space.state()["steps"] else TASK + extra_task
    # Run the agent loop with its limits; the simulated crash is caught below.
    try:
        status = run_agent(call, model, task, TOOLS, space.run_tool, max_turns=24, token_budget=40000,
                           deadline_s=120, max_output=800, check=space.unfinished, log=events.append,
                           extra={"tool_choice": {"type": "auto", "disable_parallel_tool_use": True}})["status"]
    except Interrupted:
        status = "interrupted"
        events.append({"event": "stop", "status": status})
    # Keep the log, a copy of the state and the changelog as evidence.
    runs = ROOT / "runs"
    events.insert(0, {"event": "start", "model": model, "task": task})
    (runs / f"{label}.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events),
                                         encoding="utf-8")
    shutil.copy(space.state_file, runs / f"{label}.state.json")
    changelog = space.work / "CHANGELOG.md"
    (runs / f"{label}.changelog.md").write_text(
        changelog.read_text(encoding="utf-8") if changelog.exists() else "", encoding="utf-8")
    done = [s["file"] for s in space.state()["steps"] if s["status"] == "done"]
    print(f"{label}: {status}; done={done}; replans={len(space.state()['replans'])}")


def main():
    # Print Vietnamese correctly on the Windows terminal.
    sys.stdout.reconfigure(encoding="utf-8")
    # Function to call model, later will be passed in run_agent()
    call, model = make_call(), model_name()
    (ROOT / "runs").mkdir(exist_ok=True)
    work = ROOT / "work"

    # If an earlier script was killed, work/state.json still has todo steps: resume it instead of starting over.
    steps = Workspace(work).state()["steps"]
    if any(s["status"] == "todo" for s in steps) and "--fresh" not in sys.argv:
        one_run(call, model, "run2-resumed", Workspace(work))
        return

    # Main demo: cut off after 2 finished steps, then a fresh context finishes the work.
    reset(work)
    one_run(call, model, "run1-interrupted", Workspace(work, stop_after=2))
    one_run(call, model, "run2-resumed", Workspace(work))

    # Recovery demo: a failed check changes the plan, then a crash hits after a side effect but before the save.
    other = work / "recovery"
    reset(other)
    one_run(call, model, "run3-crash-before-save", Workspace(other, crash_before_save="cart.py"), TRY_EARLY)
    one_run(call, model, "run4-recovered", Workspace(other))

    # Final check: which files still contain the old name.
    left = [n for n in PROJECT if OLD in (work / n).read_text(encoding="utf-8")]
    print("files still using the old name:", left)


if __name__ == "__main__":
    main()
