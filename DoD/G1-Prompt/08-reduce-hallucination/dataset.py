"""Load this folder's frozen data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RUNS_DIR = ROOT / "runs"


def load_jsonl(name: str) -> list[dict]:
    return [json.loads(x) for x in (DATA / name).read_text(encoding="utf-8").splitlines() if x]


def only(rows: list[dict], *keys: str) -> list[dict]:
    """Drop labels so that they never reach a prompt."""
    return [{k: r[k] for k in keys} for r in rows]
