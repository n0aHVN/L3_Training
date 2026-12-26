"""Show what the model gets: task toolsets, pages, cut text and safe retries. Usage: python demo_design.py"""
import json
from pathlib import Path

from service import Service
from tools import BY_NAME, TOOLSETS, is_write

HERE = Path(__file__).resolve().parent
ALL = {"issues:read", "issues:write"}


def demo() -> dict:
    service = Service()

    def call(name, **args):
        content, is_error = service.call(name, args, ALL)
        return content if is_error else json.loads(content)

    page_one = call("issue_search", status="open", limit=3)
    comment = {"id": "BUG-101", "body": "Safari is affected too.", "idempotency_key": "comment-101-a"}
    return {
        "toolsets": {task: {"tools": names, "writes": [n for n in names if is_write(n)]} for task, names in TOOLSETS.items()},
        "never_offered": [n for n in BY_NAME if not any(n in names for names in TOOLSETS.values())],
        "page_1": page_one,
        "page_2": call("issue_search", status="open", limit=3, cursor=page_one["next_cursor"]),
        "long_issue": call("issue_get", id="BUG-104"),
        "write": call("issue_comment", **comment),
        "same_write_retried": call("issue_comment", **comment),
        "same_key_other_text": call("issue_comment", **{**comment, "body": "Edge too."}),
        "comments_after": service.store.issues["BUG-101"]["comments"],
    }


if __name__ == "__main__":
    result = demo()
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / "design.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))
