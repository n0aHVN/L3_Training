"""One Messages API call through OpenRouter. The key is read here and never printed."""
import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "OPENROUTER_API_KEY"


def load_key() -> str:
    """From the environment, or from the nearest .env at or above this folder."""
    env_file = next((p / ".env" for p in (ROOT, *ROOT.parents) if (p / ".env").exists()), None)
    if not os.environ.get(NAME) and env_file:
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            found, _, value = line.partition("=")
            if found.strip() == NAME and value.strip():
                os.environ[NAME] = value.strip().strip("'\"")
    if not os.environ.get(NAME):
        raise SystemExit(f"{NAME} is not set")
    return os.environ[NAME]


# Read the key once and return call(); make_call() itself does not contact the model.
def make_call():
    headers = {"Authorization": f"Bearer {load_key()}", "Content-Type": "application/json",
               "anthropic-version": "2023-06-01"}

    # One HTTP request gives one model reply.
    def call(body: dict, timeout: float) -> dict:
        request = urllib.request.Request("https://openrouter.ai/api/v1/messages",
                                         json.dumps(body).encode("utf-8"), headers)
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return json.load(reply)

    return call
