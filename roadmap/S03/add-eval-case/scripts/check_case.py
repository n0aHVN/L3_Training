"""Check a draft case. Reads the case files and the draft, writes nothing.

    python check_case.py [--cases evaluation/cases] [--draft draft.json]   (default: standard input)
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from case_rules import read_draft  # noqa: E402

if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--cases", default="evaluation/cases")
    args.add_argument("--draft")
    options = args.parse_args()
    _, _, errors = read_draft(Path(options.cases), options.draft)
    print("\n".join(f"ERROR: {e}" for e in errors) if errors else "OK")
    sys.exit(1 if errors else 0)
