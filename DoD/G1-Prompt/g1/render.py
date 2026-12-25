"""Strict rendering of versioned prompt templates (DoD item 10)."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
CALL_LOG = ROOT / "10-versioned-templates" / "calls.jsonl"
MAX_VAR_CHARS = 20_000

env = Environment(
    loader=FileSystemLoader(PROMPTS),
    undefined=StrictUndefined,
    autoescape=True,
    keep_trailing_newline=True,
)


def sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _check_size(value) -> None:
    if isinstance(value, str) and len(value) > MAX_VAR_CHARS:
        raise ValueError(f"variable longer than {MAX_VAR_CHARS} characters")
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            _check_size(item)


def render(template_id: str, version: int, **variables) -> tuple[str, dict]:
    """Return the prompt and the metadata that identifies it."""
    _check_size(variables)
    name = f"{template_id}.v{version}.j2"
    text = env.get_template(name).render(**variables)
    source = (PROMPTS / name).read_text(encoding="utf-8")
    meta = {
        "template_id": template_id,
        "version": version,
        "template_sha": sha12(source),
        "prompt_sha": sha12(text),
    }
    return text, meta


def log_call(meta: dict, path: Path = CALL_LOG, **extra) -> dict:
    row = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **meta, **extra}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row) + "\n")
    return row
