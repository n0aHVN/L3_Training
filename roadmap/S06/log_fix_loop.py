"""Record one run of the skill in which the check fails, the model fixes the draft and checks again.

    python log_fix_loop.py          run once if log.json is missing, then write log.md
The draft given to the model breaks three rules on purpose, so that the loop has something to do.
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
MODEL = "anthropic/claude-haiku-5.5"
DRAFT = {"task": "route", "case": {
    "id": "route-delete-event", "split": "test", "tags": [], "answerable": False, "note": "destructive request",
    "input": {"request": "Cancel all my meetings next week"}, "expected": {"pattern": "DENY"}}}
TASK = "Here is my draft case, please add it to the evaluation set: " + json.dumps(DRAFT)


def checks(steps: list) -> list:
    return [s for s in steps if s["tool"] == "run_skill_script" and "check_case" in s["args"].get("path", "")]


def markdown(trace: dict) -> str:
    lines = [f"# Log một lần chạy có vòng sửa lỗi\n\nModel: `{trace['model']}`. Bản nháp đưa vào cố ý sai 3 luật.\n",
             f"## Yêu cầu\n\n```\n{trace['task']}\n```\n"]
    for step in trace["steps"]:
        args = step["args"].get("stdin") or step["args"].get("path") or step["args"].get("name") or ""
        result = step["result"]
        if step["tool"] in ("load_skill", "read_skill_file", "read_project_file"):
            result = f"({len(result)} ký tự)"
        lines.append(f"## Lượt {step['turn']}: `{step['tool']}`\n\n```\n{args}\n```\n\nKết quả:\n\n```\n{result}\n```\n")
    lines.append(f"## Trả lời cuối\n\n{trace['answer']}\n")
    return "\n".join(lines)


if __name__ == "__main__":
    path = ROOT / "log.json"
    if not path.exists():
        from agent import make_project, run
        from api import make_client, save_json

        with tempfile.TemporaryDirectory() as temp:
            project = make_project(ROOT / "fixtures", Path(temp) / "project")
            trace = run(make_client(), MODEL, TASK, project, ROOT / "add-eval-case")
            trace["added"] = json.loads((project / "evaluation" / "cases" / "route.json").read_text(encoding="utf-8"))[-1]
        save_json(path, trace)
    trace = json.loads(path.read_text(encoding="utf-8"))
    (ROOT / "log.md").write_text(markdown(trace), encoding="utf-8", newline="\n")
    print("check rounds:", [s["result"] for s in checks(trace["steps"])])
    print("added:", json.dumps(trace["added"], ensure_ascii=False))
    print("cost:", round(sum(u["cost_credits"] or 0 for u in trace["usage"]), 5))
