"""Call OpenRouter chat completions and keep what each call returned (DoD items 7 and 9)."""
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# The nearest .env at or above this folder.
ENV_FILE = next((p / ".env" for p in (ROOT, *ROOT.parents) if (p / ".env").exists()), ROOT / ".env")
KEY = "OPENROUTER_API_KEY"
MODEL_VAR = "OPENROUTER_MODEL"
BASE = "https://openrouter.ai/api/v1"
REFUSAL_ERRORS = ("refusal", "content_policy_violation")


def load_setting(name: str, path: Path = ENV_FILE) -> str:
    """Read one setting from the environment or .env into the environment. Nothing is printed."""
    if not os.environ.get(name) and path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            found, sep, value = line.partition("=")
            value = value.strip().strip("'\"")
            if sep and found.strip() == name and value:
                os.environ[name] = value
                break
    if not os.environ.get(name):
        raise SystemExit(f"{name} is empty: add it to {path}")
    return os.environ[name]


def load_model(path: Path = ENV_FILE) -> str:
    """The model slug. Anything else is rejected unprinted, in case a key was pasted here."""
    model = load_setting(MODEL_VAR, path)
    if not re.fullmatch(r"~?[\w.-]+/[\w.:-]+", model):
        raise SystemExit(f"{MODEL_VAR} does not look like vendor/model")
    return model


def make_client():
    """A function that posts one request body and returns the decoded reply."""
    key = load_setting(KEY)

    def post(body: dict) -> dict:
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        if body["model"].startswith("anthropic/"):
            # Without this header OpenRouter drops "strict" on tools for Anthropic models.
            headers["x-anthropic-beta"] = "structured-outputs-2025-11-13"
        request = urllib.request.Request(f"{BASE}/chat/completions", json.dumps(body).encode("utf-8"), headers)
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            try:
                data = json.loads(text)
            except ValueError:
                data = {}
            return data if "error" in data else {"error": {"code": e.code, "message": text[:300]}}

    return post


def error_of(response: dict) -> dict | None:
    return response.get("error") or (response.get("choices") or [{}])[0].get("error")


def stop_of(response: dict) -> str:
    """Why the call ended: stop, tool_calls, length, refusal, error, or what the provider said."""
    error = error_of(response)
    if error:
        meta = error.get("metadata") or {}
        refused = meta.get("error_type") in REFUSAL_ERRORS or "flagged_input" in meta
        return "refusal" if refused else "error"
    choice = response["choices"][0]
    native = choice.get("native_finish_reason")
    if choice["message"].get("refusal") or native == "refusal" or choice.get("finish_reason") == "content_filter":
        return "refusal"
    return native if native == "schema_enforcement_failed" else str(choice.get("finish_reason"))


def send(client, body: dict) -> dict:
    """One call with the wall-clock time added. An error is raised, so it is never saved as a result."""
    start = time.perf_counter()
    response = client(body)
    if stop_of(response) == "error":
        error = error_of(response) or {}
        raise SystemExit(f"OpenRouter error, nothing saved: {error.get('code')} {error.get('message')}")
    response["latency_s"] = round(time.perf_counter() - start, 2)
    response["requested_model"] = body.get("model")
    return response


def same_model(paths: list[Path], model: str) -> None:
    """Saved responses from one model are never mixed with calls to another."""
    others = {load_json(p).get("requested_model") for p in paths if p.exists()} - {model}
    if others:
        raise SystemExit(f"saved responses come from {sorted(map(str, others))}, not {model}; move them aside first")


def message_of(response: dict) -> dict:
    return (response.get("choices") or [{}])[0].get("message") or {}


def reply_text(response: dict) -> str:
    return message_of(response).get("content") or ""


def usage_of(response: dict) -> dict:
    usage = response.get("usage") or {}
    return {
        "input_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "cost_credits": usage.get("cost"),
    }


def model_info(model: str) -> dict:
    """The public model list entry: no key needed and nothing about this project is sent."""
    with urllib.request.urlopen(f"{BASE}/models", timeout=60) as reply:
        listed = json.load(reply)["data"]
    found = next((m for m in listed if m["id"] == model), None)
    if found is None:
        raise SystemExit(f"{model} is not in the OpenRouter model list")
    keys = ("id", "supported_parameters", "reasoning", "pricing")
    return {k: found.get(k) for k in keys}


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    # python api.py: what the chosen model supports and costs. Uses no key and no quota.
    print(json.dumps(model_info(load_model()), indent=2))
