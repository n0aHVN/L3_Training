"""Which skill does the model load for each prompt, with the old and the new description?

    python trigger.py          run what is missing, then score
    python trigger.py score    score the saved replies only (no model, no key)

The model sees the name and description of add-eval-case and of four other skills of the same project, and one tool,
load_skill. One call per prompt; each prompt runs twice per description.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from api import load_json, make_client, message_of, save_json, send, usage_of  # noqa: E402

MODEL = "anthropic/claude-haiku-5.5"
NAME = "add-eval-case"
REPEATS = ("a", "b")
SYSTEM = """You are a coding assistant in a software project. You have skills. A skill is a set of instructions for one
kind of task. If a skill below matches the task, call load_skill with its name before doing anything else. If none
matches, answer in one short sentence and load nothing.

Skills:
{skills}"""
TOOL = {"type": "function", "function": {
    "name": "load_skill", "description": "Load the instructions of one skill.",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}}


def descriptions() -> dict[str, str]:
    head = (ROOT / NAME / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
    final = next(line.split(": ", 1)[1] for line in head.splitlines() if line.startswith("description: "))
    return {"v1": (ROOT / "description-v1.txt").read_text(encoding="utf-8").strip(), "v2": final}


def loaded(response: dict) -> list[str]:
    names = []
    for call in message_of(response).get("tool_calls") or []:
        try:
            names.append(json.loads(call["function"]["arguments"])["name"])
        except (ValueError, KeyError, TypeError):
            names.append("?")
    return names


def run_missing() -> None:
    client = None
    siblings = load_json(ROOT / "siblings.json")
    for version, description in descriptions().items():
        listing = "\n".join(f"- {n}: {d}" for n, d in [(NAME, description), *siblings.items()])
        for repeat in REPEATS:
            for item in load_json(ROOT / "prompts.json"):
                path = ROOT / "runs" / f"{version}-{item['id']}-{repeat}.json"
                if path.exists():
                    continue
                client = client or make_client()
                response = send(client, {"model": MODEL, "max_tokens": 2000, "tools": [TOOL], "messages": [
                    {"role": "system", "content": SYSTEM.format(skills=listing)},
                    {"role": "user", "content": item["prompt"]}]})
                save_json(path, {"model": MODEL, "description": description, "loaded": loaded(response),
                                 "text": message_of(response).get("content"), "usage": usage_of(response)})
                print(path.name, loaded(response), flush=True)


def score() -> dict:
    prompts = load_json(ROOT / "prompts.json")
    results = {"model": MODEL, "summary": {}, "prompts": {}}
    for version in descriptions():
        tp = fp = fn = tn = 0
        for item in prompts:
            for repeat in REPEATS:
                got = load_json(ROOT / "runs" / f"{version}-{item['id']}-{repeat}.json")["loaded"]
                fired = NAME in got
                results["prompts"].setdefault(item["id"], {})[f"{version}-{repeat}"] = got
                tp += item["should"] and fired
                fn += item["should"] and not fired
                fp += fired and not item["should"]
                tn += not fired and not item["should"]
        results["summary"][version] = {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
                                       "precision": round(tp / (tp + fp), 3) if tp + fp else None,
                                       "recall": round(tp / (tp + fn), 3)}
    results["summary"]["cost_usd"] = round(sum(load_json(p)["usage"]["cost_credits"] or 0
                                              for p in (ROOT / "runs").glob("*.json")), 5)
    return results


if __name__ == "__main__":
    if sys.argv[1:] != ["score"]:
        run_missing()
    results = score()
    save_json(ROOT / "results.json", results)
    print(json.dumps(results["summary"], indent=2))
