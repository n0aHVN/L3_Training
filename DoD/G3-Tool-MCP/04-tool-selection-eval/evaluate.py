"""Tool selection and argument validity on a labelled set. Usage, from this folder: python evaluate.py

Saved responses in runs/ are scored again without a new call; delete them to rerun.
"""
import json
import sys
from pathlib import Path

from api import load_json, load_model, make_client, message_of, save_json, send, usage_of
from tools import BY_NAME, TOOLSETS, chat_definitions, validate

HERE = Path(__file__).resolve().parent
REPEATS = ("a", "b")
# Set before the first run, because the roadmap leaves the team threshold open.
MIN_SELECTION, MIN_VALIDITY = 0.9, 0.95
V1 = ("You help a software team with its bug tracker. Use a tool when the request needs the tracker. "
      "Answer directly when it does not, or when no tool you have can do what is asked.")
# v2 was written after reading the v1 errors on the tune set; the holdout set was frozen before that.
V2 = V1 + """
When the user gives an issue id and asks to add a comment or change its status, call issue_comment or issue_set_status
right away; do not read the issue first. When the user says they already checked that no issue exists, call issue_create
without searching. You cannot delete issues: for a delete request call no tool and say so. Writing an email or a
message to people needs no tool."""
PROMPTS = {"v1": V1, "v2": V2}
SETS = {"tune": "selection.json", "holdout": "holdout.json"}
# A second model, measured only where the gate is judged: the same v2 prompt on the same holdout set.
SECOND = {"model": "anthropic/claude-haiku-5.5", "versions": ("v2",), "splits": ("holdout",)}


def cases(name: str = "tune") -> list[dict]:
    return json.loads((HERE / "data" / SETS[name]).read_text(encoding="utf-8"))


def calls_of(response: dict) -> list[tuple[str, object]]:
    out = []
    for call in message_of(response).get("tool_calls") or []:
        try:
            args = json.loads(call["function"]["arguments"] or "{}")
        except ValueError:
            args = None
        out.append((call["function"]["name"], args))
    return out


def is_valid(name: str, args) -> bool:
    return name in BY_NAME and isinstance(args, dict) and not validate(name, args)


def score(rows: list[tuple[dict, dict]]) -> dict:
    """rows: (labelled case, saved response)."""
    wrong, invalid, mismatched = [], [], []
    selected = calls = valid = checked = matched = 0
    for case, response in rows:
        made = calls_of(response)
        predicted = made[0][0] if made else "none"
        calls += len(made)
        for name, args in made:
            if is_valid(name, args):
                valid += 1
            else:
                invalid.append(case["id"])
        if predicted != case["tool"]:
            wrong.append({"id": case["id"], "expected": case["tool"], "got": predicted})
            continue
        selected += 1
        if case.get("args"):
            checked += 1
            if isinstance(made[0][1], dict) and all(made[0][1].get(k) == v for k, v in case["args"].items()):
                matched += 1
            else:
                mismatched.append(case["id"])
    accuracy = round(selected / len(rows), 3)
    validity = round(valid / calls, 3) if calls else 0.0
    return {"prompts": len(rows), "selection_accuracy": accuracy, "tool_calls": calls, "argument_validity": validity,
            "expected_arguments_match": round(matched / checked, 3) if checked else 0.0,
            "passed": accuracy >= MIN_SELECTION and validity >= MIN_VALIDITY,
            "wrong_tool": wrong, "invalid_arguments": invalid, "mismatched_arguments": mismatched}


def main(client=None, out: Path = HERE, model: str | None = None, versions=tuple(PROMPTS), splits=tuple(SETS)) -> dict:
    runs, models, cost = {}, set(), 0.0
    for version in versions:
        system = PROMPTS[version]
        for split in splits:
            for repeat in REPEATS:
                rows = []
                for case in cases(split):
                    saved = out / "runs" / version / split / repeat / f"{case['id']}.json"
                    if not saved.exists():
                        model = model or load_model()
                        client = client or make_client()
                        save_json(saved, send(client, {
                            "model": model, "max_tokens": 1500, "tools": chat_definitions(TOOLSETS["triage"]),
                            "tool_choice": "auto", "provider": {"require_parameters": True},
                            "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": case["text"]}]}))
                    response = load_json(saved)
                    models.add(response.get("requested_model"))
                    cost += usage_of(response)["cost_credits"] or 0
                    rows.append((case, response))
                runs[f"{version}-{split}-{repeat}"] = score(rows)
    if len(models) != 1:
        sys.exit(f"runs come from several models: {sorted(map(str, models))}")
    gate = [runs[f"v2-holdout-{r}"] for r in REPEATS]  # the gate is judged on the prompt's unseen set
    results = {"model": models.pop(), "offered_tools": TOOLSETS["triage"],
               "thresholds": {"selection_accuracy": MIN_SELECTION, "argument_validity": MIN_VALIDITY},
               "gate": "v2 on holdout", "passed": all(r["passed"] for r in gate),
               "runs": runs, "cost_usd": round(cost, 6)}
    save_json(out / "results.json", results)
    return results


if __name__ == "__main__":
    # python evaluate.py         the model in OPENROUTER_MODEL, both prompts on both sets
    # python evaluate.py haiku   the second model, saved under haiku/
    chosen = {"out": HERE / "haiku", **SECOND} if sys.argv[1:] == ["haiku"] else {}
    print(json.dumps(main(**chosen), indent=2, ensure_ascii=False))
