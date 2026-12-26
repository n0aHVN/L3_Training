"""Claude Messages API through OpenRouter. The key is read from the environment or .env and never printed."""
import json
import urllib.error
import urllib.request

from api import BASE, KEY, load_setting

MODEL = "anthropic/claude-sonnet-5.5"
BETA = "structured-outputs-2025-11-13"  # without it OpenRouter drops "strict" for Anthropic models


def make_claude_client():
    key = load_setting(KEY)

    def post(body: dict) -> dict:
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                   "anthropic-version": "2023-06-01", "x-anthropic-beta": BETA, "anthropic-beta": BETA}
        request = urllib.request.Request(f"{BASE}/messages", json.dumps(body).encode("utf-8"), headers)
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                return {"http_status": reply.status, **json.load(reply)}
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            try:
                data = json.loads(text)
            except ValueError:
                data = {"error": {"message": text[:500]}}
            return {"http_status": e.code, **data}

    return post


def public(response: dict) -> dict:
    """What is worth publishing: drop account-specific fields an error may carry."""
    out = {k: v for k, v in response.items() if k not in ("user_id", "openrouter_metadata")}
    error = out.get("error")
    if isinstance(error, dict):
        out["error"] = {k: v for k, v in error.items() if k in ("type", "code", "message", "metadata")}
    return out
