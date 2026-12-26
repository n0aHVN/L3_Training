"""Record what the model receives for typical mistakes. Usage: python demo_errors.py"""
import json
from pathlib import Path

from service import Service

HERE = Path(__file__).resolve().parent
ALL = {"issues:read", "issues:write"}
CASES = [
    ("wrong id format", "issue_get", {"id": "104"}),
    ("unknown id", "issue_get", {"id": "BUG-999"}),
    ("value outside the enum", "issue_search", {"severity": "critical"}),
    ("page too large", "issue_search", {"limit": 500}),
    ("missing idempotency key", "issue_comment", {"id": "BUG-101", "body": "Still broken."}),
    ("extra argument", "issue_get", {"id": "BUG-101", "verbose": True}),
    ("unknown tool", "issue_close", {"id": "BUG-101"}),
    ("no-op change", "issue_set_status", {"id": "BUG-107", "status": "resolved", "idempotency_key": "status-107-a"}),
]


def record() -> list[dict]:
    rows = []
    for case, name, args in CASES:
        content, is_error = Service().call(name, args, ALL)
        rows.append({"case": case, "tool": name, "arguments": args, "is_error": is_error, "message": content})
    return rows


if __name__ == "__main__":
    rows = record()
    (HERE / "runs").mkdir(exist_ok=True)
    (HERE / "runs" / "errors.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8", newline="\n")
    for row in rows:
        print(f"{row['case']}: {row['message']}")
