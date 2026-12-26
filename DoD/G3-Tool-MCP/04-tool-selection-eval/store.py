"""An in-memory bug tracker seeded from data/issues.json. Nothing is written back to disk."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "issues.json"
MAX_DESCRIPTION = 600
MAX_TITLE = 80


class ToolError(Exception):
    """An expected failure, worded so the model knows what to do next."""


def cut(value: str, limit: int) -> str:
    return value if len(value) <= limit else f"{value[:limit]}... [{len(value) - limit} more characters]"


class IssueStore:
    def __init__(self, path: Path = DATA):
        self.issues = {i["id"]: i for i in json.loads(path.read_text(encoding="utf-8"))}
        self.next_number = max(int(k.split("-")[1]) for k in self.issues) + 1

    def _find(self, issue_id: str) -> dict:
        if issue_id not in self.issues:
            raise ToolError(f"{issue_id} does not exist. Call issue_search to find the right id.")
        return self.issues[issue_id]

    def search(self, query="", status=None, severity=None, component=None, limit=5, cursor=None) -> dict:
        wanted = {"status": status, "severity": severity, "component": component}
        words = query.lower().split()
        found = [i for i in self.issues.values()
                 if all(w in f"{i['title']} {i['description']}".lower() for w in words)
                 and all(v is None or i[k] == v for k, v in wanted.items())]
        ids = [i["id"] for i in found]
        if cursor:
            if cursor not in ids:
                raise ToolError("cursor is not from this search. Call again without cursor.")
            found = found[ids.index(cursor) + 1:]
        page = found[:limit]
        return {"total_matches": len(ids),
                "issues": [{"id": i["id"], "title": cut(i["title"], MAX_TITLE), "status": i["status"],
                            "severity": i["severity"], "component": i["component"]} for i in page],
                "next_cursor": page[-1]["id"] if len(found) > limit else None}

    def get(self, id: str) -> dict:
        issue = self._find(id)
        return {**{k: issue[k] for k in ("id", "title", "status", "severity", "component")},
                "description": cut(issue["description"], MAX_DESCRIPTION),
                "comments_total": len(issue["comments"]), "latest_comments": issue["comments"][-3:]}

    def create(self, title: str, description: str, severity: str, component: str) -> dict:
        issue_id = f"BUG-{self.next_number}"
        self.next_number += 1
        self.issues[issue_id] = {"id": issue_id, "title": title, "description": description, "severity": severity,
                                 "component": component, "status": "open", "comments": []}
        return {"id": issue_id, "status": "open"}

    def comment(self, id: str, body: str) -> dict:
        issue = self._find(id)
        issue["comments"].append(body)
        return {"id": id, "comments_total": len(issue["comments"])}

    def set_status(self, id: str, status: str) -> dict:
        issue = self._find(id)
        if issue["status"] == status:
            raise ToolError(f"{id} is already {status}. No change was made.")
        previous, issue["status"] = issue["status"], status
        return {"id": id, "status": status, "previous_status": previous}

    def delete(self, id: str) -> dict:
        self._find(id)
        del self.issues[id]
        return {"id": id, "deleted": True}
