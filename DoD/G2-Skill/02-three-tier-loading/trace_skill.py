"""Record one real three-tier loading trace. Usage, from this folder: python trace.py

A saved trace is not run again; delete traces/ to rerun.
"""
import json
from pathlib import Path

from agent import discover, run
from api import load_model, make_client, save_json

HERE = Path(__file__).resolve().parent
TASK = """Triage these two bug reports.

r1: On the web checkout page the Pay button does nothing for every customer since 9am.
r2: pls help it is broken again!!!"""
UNRELATED = "Explain in two sentences what load testing is."


def skills() -> dict:
    return discover([HERE / "bug-report-triage", *sorted(p for p in (HERE / "catalog").iterdir())])


def main(client=None, out: Path = HERE / "traces", model: str | None = None) -> None:
    for name, task in (("triage", TASK), ("unrelated", UNRELATED)):
        saved = out / f"{name}.json"
        if saved.exists():
            continue
        model = model or load_model()
        client = client or make_client()
        save_json(saved, {"model": model, "task": task, **run(client, model, task, skills())})
    for saved in sorted(out.glob("*.json")):
        data = json.loads(saved.read_text(encoding="utf-8"))
        print(saved.stem, "->", data["loaded"] or "no skill loaded")
        for row in data["trace"]:
            print(f"  turn {row['turn']} tier {row['tier']}: {row['what']} ({row['chars']} chars)")


if __name__ == "__main__":
    main()
