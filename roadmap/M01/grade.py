"""Quality in points, by code only: do the tests catch bugs, are the docs complete, did the review find the breaks."""
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Four bugs put into price.py one at a time. Good tests must fail on each of them.
MUTANTS = {
    "discount adds": ("(100 - percent)", "(100 + percent)"),
    "no percent check": ("if not 0 <= percent <= 100:", "if False:"),
    "tax default": ("rate=0.1", "rate=0.2"),
    "empty total": ("return None", "return 0"),
}
# What the docs must mention, and the rule breaks that are really in price.py.
DOCS = {"every function": r"(?s)(?=.*discount)(?=.*addTax)(?=.*total)", "ValueError": r"ValueError",
        "default rate": r"0\.1\b|10\s?%", "None when empty": r"None"}
BREAKS = {("addTax", 1), ("addTax", 2), ("addTax", 3), ("total", 4)}
# Also true (negative prices are accepted). Added after the first runs: no point for them, but no penalty either.
ALSO_TRUE = {("discount", 3), ("total", 3)}


# Model-written tests are run on this machine, so only plain tests are accepted.
def safe(source: str) -> bool:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
            [node.module] if isinstance(node, ast.ImportFrom) else [])
        if any(n not in ("pytest", "price", "math") for n in names):
            return False
        if isinstance(node, ast.Name) and node.id in ("open", "exec", "eval", "compile", "getattr", "globals"):
            return False
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return False
    return True


# Run a test file against one version of price.py in an empty folder.
def tests_pass(price: str, tests: str) -> bool:
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "price.py").write_text(price, encoding="utf-8")
        Path(folder, "test_price.py").write_text(tests, encoding="utf-8")
        return subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=folder,
                              capture_output=True, timeout=60).returncode == 0


# The rule breaks listed in a review, as (function, rule number).
def listed(review: str) -> set:
    return {(m[1], int(m[2])) for m in re.finditer(r"(\w+)(?:\(.*?\))?`?\s*\|\s*(?:rule\s*)?(\d)", review, re.I)}


# 13 points: 5 for the tests, 4 for the docs, 4 for the review minus wrong claims.
def grade(price: str, files: dict) -> dict:
    tests, points = files.get("test_price.py", ""), {}
    good = bool(tests) and safe(tests) and tests_pass(price, tests)
    points["tests"] = int(good) + sum(good and not tests_pass(price.replace(*m), tests) for m in MUTANTS.values())
    points["docs"] = sum(bool(re.search(p, files.get("docs.md", ""))) for p in DOCS.values())
    found = listed(files.get("review.md", ""))
    points["review"] = max(0, len(found & BREAKS) - len(found - BREAKS - ALSO_TRUE))
    return {**points, "total": sum(points.values())}
