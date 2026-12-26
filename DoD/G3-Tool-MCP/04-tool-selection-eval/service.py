"""The one path every call takes: known tool, permission, valid arguments, idempotency, execution."""
import json

from store import IssueStore, ToolError
from tools import BY_NAME, is_write, validate

HANDLERS = {"issue_search": "search", "issue_get": "get", "issue_create": "create", "issue_comment": "comment",
            "issue_set_status": "set_status", "issue_delete": "delete"}


class Service:
    def __init__(self, store: IssueStore | None = None):
        self.store = store or IssueStore()
        self.ledger: dict = {}
        self.audit: list[dict] = []  # writes and denials; never holds credentials

    def call(self, name: str, args: dict, scopes: set, client: str = "local") -> tuple[str, bool]:
        """Return the text for the model and whether it is an error."""
        outcome, result = self._call(name, args, scopes, client)
        if outcome != "ok" or is_write(name):
            self.audit.append({"client": client, "tool": name, "outcome": outcome})
        if outcome in ("ok", "replayed"):
            return json.dumps(result, ensure_ascii=False), False
        return result, True

    def _call(self, name, args, scopes, client):
        if name not in BY_NAME:
            return "unknown_tool", f"Unknown tool {name!r}. Available tools: {', '.join(BY_NAME)}."
        scope = BY_NAME[name]["scope"]
        if scope not in scopes:
            return "denied", (f"Permission denied: {name} needs the scope {scope}, which this connection does not have. "
                              "Do not retry. Tell the user to ask an administrator.")
        errors = validate(name, args)
        if errors:
            return "invalid", f"Invalid arguments. {' '.join(errors)} Fix them and call again."
        arguments = dict(args)
        key = arguments.pop("idempotency_key", None)
        if key and (client, name, key) in self.ledger:
            earlier, result = self.ledger[client, name, key]
            if earlier != arguments:
                return "key_reused", (f"idempotency_key {key} was already used with other arguments. "
                                      "Use a new key for a new change.")
            return "replayed", {**result, "replayed": True}
        try:
            result = getattr(self.store, HANDLERS[name])(**arguments)
        except ToolError as e:
            return "failed", str(e)
        if key:
            self.ledger[client, name, key] = (arguments, result)
        return "ok", result
