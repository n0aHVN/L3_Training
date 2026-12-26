"""Run one prompt version on one set and score it.

python evaluate.py run v1 tuning 1     # call the model; saved answers are not asked again
python evaluate.py report              # score every saved answer again, no model call
"""
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import llm
import mockapp

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
REPEATS = "abcde"


def cases(split: str) -> list[dict]:
    return json.loads((HERE / "data" / f"{split}.json").read_text(encoding="utf-8"))


def prompt_hash(version: str) -> str:
    """The same identifier PromptTemplate.java computes."""
    folder = HERE / "prompts" / version
    text = "\0".join((folder / n).read_text(encoding="utf-8") for n in ("system.md", "user.md", "schema.json"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def ask(version: str, case: dict, path: Path) -> None:
    prompt = mockapp.load_prompt(version)
    messages = mockapp.render(prompt, case["input"])
    saved = {"prompt": version, "prompt_sha256": prompt_hash(version), "case": case["id"], "attempts": []}
    for _ in range(2):  # the Mock Project corrects an invalid answer once, then stops
        reply = llm.complete(messages, "email_analysis", prompt["schema"])
        if "error" in reply:
            print(f"  {path.parent.name}/{case['id']}: not measured ({reply['error']})")
            return
        saved["attempts"].append(reply)
        step, errors, _record = mockapp.validate(reply["content"], prompt["schema"], case["input"])
        if step is None:
            break
        messages += [{"role": "assistant", "content": reply["content"]},
                     {"role": "user", "content": mockapp.correction(errors)}]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def run(version: str, split: str, repeats: int) -> None:
    jobs = []
    for repeat in REPEATS[:repeats]:
        for case in cases(split):
            path = RUNS / f"{version}-{split}-{repeat}" / f"{case['id']}.json"
            if path.exists():
                if json.loads(path.read_text(encoding="utf-8"))["prompt_sha256"] != prompt_hash(version):
                    raise SystemExit(f"{path} was made with another text of {version}; move runs/ aside first")
            else:
                jobs.append((version, case, path))
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda job: ask(*job), jobs))
    print(f"{version} {split}: {len(jobs)} cases asked")


def fields(record: dict | None, expected: dict) -> dict:
    """Which expected values the record has. An invalid answer has none of them."""
    out = {}
    for path, wanted in expected.items():
        value = record
        for key in path.split("."):
            value = None if value is None else value[key]
        if isinstance(value, bool):
            value = "true" if value else "false"
        out[path] = (value == wanted, value)
    return out


def score_answer(saved: dict, case: dict, attempt: int) -> dict:
    prompt = mockapp.load_prompt(saved["prompt"])
    content = saved["attempts"][attempt]["content"]
    step, errors, record = mockapp.validate(content, prompt["schema"], case["input"])
    checked = fields(record, case["expected"])
    return {"failed_step": step, "errors": errors, "fields": checked,
            "passed": step is None and all(ok for ok, _ in checked.values())}


def summary() -> dict:
    out = {}
    for split in ("tuning", "holdout"):
        by_id = {c["id"]: c for c in cases(split)}
        for folder in sorted(RUNS.glob(f"*-{split}-*")):
            version = folder.name.split("-")[0]
            total = out.setdefault(f"{version} {split}", {
                "answers": 0, "first_valid": 0, "first_passed": 0, "final_valid": 0, "final_passed": 0,
                "fields": 0, "fields_right": 0, "cost": 0.0, "failed": {}})
            for path in sorted(folder.glob("*.json")):
                saved = json.loads(path.read_text(encoding="utf-8"))
                case = by_id[saved["case"]]
                first, final = score_answer(saved, case, 0), score_answer(saved, case, -1)
                total["answers"] += 1
                total["first_valid"] += first["failed_step"] is None
                total["first_passed"] += first["passed"]
                total["final_valid"] += final["failed_step"] is None
                total["final_passed"] += final["passed"]
                total["fields"] += len(first["fields"])
                total["fields_right"] += sum(ok for ok, _ in first["fields"].values())
                total["cost"] += sum(a["usage"].get("cost") or 0 for a in saved["attempts"])
                if not first["passed"]:
                    why = [f"{k}={v!r}" for k, (ok, v) in first["fields"].items() if not ok and first["failed_step"] is None]
                    if first["failed_step"]:
                        why = [f"{first['failed_step']}: {'; '.join(first['errors'])}"]
                    total["failed"].setdefault(saved["case"], []).append(", ".join(why))
    return out


def table(result: dict) -> str:
    """The comparison as Markdown: totals per version, then every holdout case."""
    lines = ["# Comparison of the prompt versions", "",
             "Made by `python evaluate.py report` from the saved answers in `runs/`. Do not edit.", "",
             "| Set | Version | Answers | Valid (first answer) | Right (first answer) | Right after one correction | Fields right | Cost, USD |",
             "|---|---|---|---|---|---|---|---|"]
    for name, t in result.items():
        version, split = name.split()
        n = t["answers"]
        lines.append(f"| {split} | {version} | {n} | {t['first_valid']} ({t['first_valid'] / n:.1%}) | "
                     f"{t['first_passed']} ({t['first_passed'] / n:.1%}) | {t['final_passed']} ({t['final_passed'] / n:.1%}) | "
                     f"{t['fields_right']}/{t['fields']} | {t['cost']} |")
    versions = [name.split()[0] for name in result if name.endswith("holdout")]
    lines += ["", "## Holdout case by case (right first answers)", "",
              "| Case | What it tests | " + " | ".join(versions) + " |", "|---|---|" + "---|" * len(versions)]
    for case in cases("holdout"):
        cells = []
        for version in versions:
            files = sorted(RUNS.glob(f"{version}-holdout-*/{case['id']}.json"))
            right = sum(score_answer(json.loads(f.read_text(encoding="utf-8")), case, 0)["passed"] for f in files)
            cells.append(f"{right}/{len(files)}")
        lines.append(f"| {case['id']} | {case['note']} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def report() -> None:
    result = summary()
    for total in result.values():
        total["cost"] = round(total["cost"], 6)
    (HERE / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8", newline="\n")
    (HERE / "report.md").write_text(table(result), encoding="utf-8", newline="\n")
    for name, t in result.items():
        n = t["answers"]
        print(f"{name}: valid {t['first_valid']}/{n}, right {t['first_passed']}/{n} ({t['first_passed'] / n:.1%}), "
              f"after one correction {t['final_passed']}/{n}, fields {t['fields_right']}/{t['fields']}, ${t['cost']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    else:
        report()
