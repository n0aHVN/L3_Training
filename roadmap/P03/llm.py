"""Call OpenRouter the way the Mock Project does (strict JSON schema), and keep what came back."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "upstage/solar-mini-4-5"  # the model of the Mock Project's baseline
KEY = "OPENROUTER_API_KEY"
URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_TOKENS = 4000  # app.llm.max-output-tokens of the Mock Project


def _key() -> str:
    """The key from the environment, or from the nearest env file above this folder. It is never printed."""
    if not os.environ.get(KEY):
        here = Path(__file__).resolve().parent
        for folder in (here, *here.parents):
            settings = folder / ".env"
            if settings.exists():
                for line in settings.read_text(encoding="utf-8-sig").splitlines():
                    name, sep, value = line.partition("=")
                    if sep and name.strip() == KEY and value.strip():
                        os.environ[KEY] = value.strip().strip("'\"")
                break
    if not os.environ.get(KEY):
        raise SystemExit(f"{KEY} is not set")
    return os.environ[KEY]


def complete(messages: list[dict], schema_name: str, schema: dict) -> dict:
    """One model call. A temporary failure is tried again, at most three times."""
    body = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": MAX_TOKENS,
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": schema_name, "strict": True, "schema": schema}},
        "provider": {"require_parameters": True},
    }
    headers = {"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"}
    for attempt in range(4):
        request = urllib.request.Request(URL, json.dumps(body).encode("utf-8"), headers)
        try:
            with urllib.request.urlopen(request, timeout=90) as reply:
                data = json.load(reply)
            choice = (data.get("choices") or [{}])[0]
            content = (choice.get("message") or {}).get("content") or ""
            if content:
                usage = data.get("usage") or {}
                return {"model": data.get("model", MODEL), "content": content,
                        "finish_reason": choice.get("finish_reason"),
                        "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens", "cost")}}
            problem = f"no text in the reply: {(data.get('error') or {}).get('code')}"
        except urllib.error.HTTPError as error:
            problem = f"HTTP {error.code}"
            if error.code not in (408, 429) and error.code < 500:
                break
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            problem = type(error).__name__
        time.sleep(2 ** attempt)
    return {"error": problem}
