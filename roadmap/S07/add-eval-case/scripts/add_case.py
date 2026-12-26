"""Append a checked draft case to its file. Writes only <cases>/<task>.json.

    python add_case.py [--cases evaluation/cases] [--draft draft.json]   (default: standard input)

The draft is checked again. The existing text of the file is kept byte for byte and the new case is added before the
closing bracket. The new file is parsed before it replaces the old one.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from case_rules import read_draft  # noqa: E402


def append(path: Path, case: dict) -> None:
    old = path.read_bytes().decode("utf-8")
    end = old.rstrip()
    if not end.endswith("]"):
        raise SystemExit(f"REFUSED: {path} does not end with a list")
    newline = "\r\n" if "\r\n" in old else "\n"
    block = json.dumps(case, indent=2, ensure_ascii=False).replace("\n", "\n  ")
    head = end[:-1].rstrip()
    comma = "" if head.endswith("[") else ","
    new = f"{head}{comma}\n  {block}\n]\n".replace("\r\n", "\n").replace("\n", newline)
    if json.loads(new) != json.loads(old) + [case]:
        raise SystemExit(f"REFUSED: the new text of {path} would not be the old list plus this case")
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(new.encode("utf-8"))
    os.replace(temporary, path)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--cases", default="evaluation/cases")
    args.add_argument("--draft")
    options = args.parse_args()
    cases = Path(options.cases)
    task, case, errors = read_draft(cases, options.draft)
    if errors:
        print("\n".join(f"REFUSED: {e}" for e in errors))
        sys.exit(1)
    append(cases / f"{task}.json", case)
    print(f"ADDED {case['id']} to {task}.json ({case['split']})")
