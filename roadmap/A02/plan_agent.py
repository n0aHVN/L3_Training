"""The plan and progress live in state.json. Run 1 is cut off in the middle, run 2 resumes from the file."""
import json
import shutil
import sys
from pathlib import Path

from agent import run_agent
from api import make_call

# Settings: the model, the rename to do, and the original files of the small demo project.
ROOT = Path(__file__).resolve().parent
MODEL = "anthropic/claude-haiku-5.5"
OLD, NEW = "tinh_tong", "total"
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
    tool("finish_step", "Mark one file of the plan as done.", file=TEXT),
]


class Interrupted(BaseException):
    """Stands for a crash or a closed laptop. Not an Exception, so the loop cannot swallow it."""


class Workspace:
    def __init__(self, work: Path, stop_after: int | None = None):
        self.work, self.state_file, self.stop_after = work, work / "state.json", stop_after

    # Read the plan and progress from state.json; with no file yet, start with an empty plan.
    def state(self) -> dict:
        if self.state_file.exists():
            return json.loads(self.state_file.read_text(encoding="utf-8"))
        return {"goal": f"rename {OLD} to {NEW}", "steps": []}

    # Write the plan and progress to state.json. This file is the checkpoint.
    def save(self, state: dict) -> None:
        self.state_file.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # run_agent() calls this each time the model asks for a tool; name and args come from the model.
    def run_tool(self, name: str, args: dict) -> str:
        state = self.state()
        # Save the plan only once: a second plan would reset the finished steps.
        # Only file names that exist in PROJECT are kept.
        if name == "save_plan":
            if state["steps"]:
                raise ValueError("a plan already exists")
            state["steps"] = [{"file": f, "status": "todo"} for f in args["files"] if f in PROJECT]
            self.save(state)
            return "saved"
        # read_file and write_file send "path", finish_step sends "file". Unknown files are refused.
        path = args.get("path") or args.get("file")
        if path not in PROJECT:
            raise ValueError(f"unknown file; files: {', '.join(PROJECT)}")
        if name == "read_file":
            return (self.work / path).read_text(encoding="utf-8")
        # Writing the file is how the model changes the code:
        # args["content"] is the whole refactored file.
        if name == "write_file":
            (self.work / path).write_text(args["content"], encoding="utf-8")
            return "written"
        # Check that the file really was refactored (old name gone) before marking the step done.
        if name == "finish_step":
            if OLD in (self.work / path).read_text(encoding="utf-8"):
                raise ValueError(f"{path} still contains {OLD}")  # a step is done only when the file shows it
            for step in state["steps"]:
                if step["file"] == path:
                    step["status"] = "done"
            self.save(state)
            # Simulated crash: cut the run off after stop_after finished steps.
            if sum(s["status"] == "done" for s in state["steps"]) == self.stop_after:
                raise Interrupted
            return "done"
        raise ValueError(f"unknown tool {name}")


def resume_task(state: dict) -> str:
    """A fresh context gets only the goal and the saved state, not the old conversation."""
    return (f"Làm tiếp việc đang dở. Đây là state đã lưu: {json.dumps(state, ensure_ascii=False)}. "
            f"Các file trong project: {', '.join(PROJECT)}. Không gọi save_plan, chỉ làm các bước còn todo. "
            "Sửa xong file nào thì gọi finish_step cho file đó.")


def main():
    # Print Vietnamese correctly on the Windows terminal.
    sys.stdout.reconfigure(encoding="utf-8")
    # Delete the work/ folder and write the original files again, so each script run starts fresh.
    work = ROOT / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    for name, content in PROJECT.items():
        (work / name).write_text(content, encoding="utf-8")
    # Folder for the logs and state copies; it is not deleted.
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=True)

    # Function to call model, later will be passed in run_agent()
    call = make_call()

    # The loop runs 2 times:
    #   "run1-interrupted", 2:  simulate being cut off after 2 finished steps
    #   "run2-resumed", None:   no interruption, run to the end
    for label, stop_after in (("run1-interrupted", 2), ("run2-resumed", None)):
    
        # New workspace and event list. work/ and state.json stay from the previous run.
        space, events = Workspace(work, stop_after), []
        
        # Run 1 has no plan yet, so it gets TASK. Run 2 has one, so it gets the resume message.
        task = resume_task(space.state()) if space.state()["steps"] else TASK
        # Run the agent loop with its limits; the simulated crash is caught below.
        try:
            status = run_agent(call, MODEL, task, TOOLS, space.run_tool, max_turns=20, token_budget=40000,
                               deadline_s=120, max_output=800, log=events.append,
                               extra={"tool_choice": {"type": "auto", "disable_parallel_tool_use": True}})["status"]
        except Interrupted:
            status = "interrupted"
            events.append({"event": "stop", "status": status})
        # Keep the log and a copy of the state as evidence.
        (runs / f"{label}.jsonl").write_text(
            "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
        shutil.copy(space.state_file, runs / f"{label}.state.json")
        done = [s["file"] for s in space.state()["steps"] if s["status"] == "done"]
        print(f"{label}: {status}; done={done}")

    # Final check: which files still contain the old name.
    left = [n for n in PROJECT if OLD in (work / n).read_text(encoding="utf-8")]
    print("files still using the old name:", left)


if __name__ == "__main__":
    main()
