"""The host side: allow, ask or deny every call before it reaches the server, and keep secrets out of results."""


class Gate:
    def __init__(self, permissions: dict, call_server, secrets: list, approve=lambda name, args: False):
        """call_server(name, args) returns (content, is_error). approve is asked for tools in the ask list."""
        self.permissions, self.call_server, self.secrets, self.approve = permissions, call_server, secrets, approve
        self.audit: list[dict] = []

    def decide(self, name: str) -> str:
        for rule in ("deny", "ask", "allow"):  # deny wins
            if name in self.permissions.get(rule, []):
                return rule
        return "deny"  # anything not listed

    def redact(self, text: str) -> str:
        for secret in self.secrets:
            if secret:
                text = text.replace(secret, "[redacted]")
        return text

    def execute(self, name: str, args) -> tuple[str, bool]:
        rule = self.decide(name)
        if rule == "deny":
            content, is_error, ran = f"Denied by the host permission rule for {name}. Do not retry.", True, False
        elif rule == "ask" and not self.approve(name, args):
            content, is_error, ran = f"The user did not approve {name}. Do not retry.", True, False
        else:
            content, is_error = self.call_server(name, args)
            ran = True
        self.audit.append({"tool": name, "rule": rule, "sent_to_server": ran, "is_error": is_error})
        return self.redact(content), is_error
