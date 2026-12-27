"""Log one successful call and failing calls. python log_calls.py

direct: the host alone, no model. model: two real runs, the second one asks for an email id that does not exist.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(ROOT))
import tools  # noqa: E402

MODEL = "anthropic/claude-haiku-5.5"
SYSTEM = f"You help with the user's email and calendar. Today is 2026-12-26. Use the tools; do not invent data."
TASKS = {
    "success": "Lan đổi giờ buổi Alpha review thành mấy giờ?",
    "error": "Mở email có id gmail:zz9 và tóm tắt cho tôi. Nếu không mở được thì tìm thư về design review.",
}
DIRECT = [("list_events", {"date": "2026-12-28"}), ("list_events", {"date": "28/12"}),
          ("search_emails", {"query": "Lan", "limit": 500}), ("get_email", {"id": "gmail:zz9"}),
          ("delete_email", {"id": "gmail:a1"})]


def direct() -> list[dict]:
    rows = []
    for name, args in DIRECT:
        content, is_error = tools.run(name, args)
        rows.append({"tool": name, "input": args, "content": content, "is_error": is_error})
    return rows


if __name__ == "__main__":
    from api import make_client, save_json
    from loop import run

    save_json(ROOT / "runs" / "direct.json", direct())
    client = None
    for name, task in TASKS.items():
        path = ROOT / "runs" / f"model-{name}.json"
        if not path.exists():
            client = client or make_client()
            save_json(path, run(client, MODEL, SYSTEM, task, tools.definitions(), tools.run))
        trace = json.loads(path.read_text(encoding="utf-8"))
        print(name, [(s["tool_use"]["name"], s["tool_use"]["input"], s["tool_result"]["is_error"]) for s in trace["steps"]])
        print("  answer:", (trace["answer"] or "")[:300])
