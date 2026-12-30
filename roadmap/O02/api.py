"""One Messages API call through OpenRouter. The key is read here and never printed.

Errors keep their status and retry-after, so limits.py can classify them."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


# An error of one call. status 0 means no answer at all (timeout or no connection).
class ApiError(Exception):
    def __init__(self, status: int, text: str = "", retry_after: float | None = None):
        super().__init__(f"HTTP {status} {text}" if status else f"timeout {text}")
        self.status, self.retry_after = status, retry_after


# Read one setting from the environment, or from the nearest .env at or above this folder.
def setting(name: str) -> str:
    env_file = next((p / ".env" for p in (ROOT, *ROOT.parents) if (p / ".env").exists()), None)
    if not os.environ.get(name) and env_file:
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            found, _, value = line.partition("=")
            if found.strip() == name and value.strip():
                os.environ[name] = value.strip().strip("'\"")
    if not os.environ.get(name):
        raise SystemExit(f"{name} is not set")
    return os.environ[name]


# The model comes from OPENROUTER_MODEL, so no script names a model itself.
def model_name() -> str:
    return setting("OPENROUTER_MODEL")


# Read the key once and return call(); make_call() itself does not contact the model.
def make_call():
    headers = {"Authorization": f"Bearer {setting('OPENROUTER_API_KEY')}", "Content-Type": "application/json",
               "anthropic-version": "2023-06-01"}

    # One HTTP request gives one model reply. Every failure becomes an ApiError.
    def call(body: dict, timeout: float) -> dict:
        request = urllib.request.Request("https://openrouter.ai/api/v1/messages",
                                         json.dumps(body).encode("utf-8"), headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as error:
            wait = error.headers.get("retry-after") or ""
            raise ApiError(error.code, error.read().decode("utf-8", "replace")[:200],
                           float(wait) if wait.isdigit() else None) from None
        except (TimeoutError, urllib.error.URLError) as error:
            raise ApiError(0, str(error)) from None

    return call
