"""The documented scope of the script is checked against its code and its behaviour."""
import ast
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).parent / "bug-report-triage"
SCRIPT = SKILL / "scripts" / "validate_records.py"


def test_every_script_is_documented():
    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    for script in (SKILL / "scripts").glob("*.py"):
        assert f"`scripts/{script.name}`" in readme


def test_the_script_only_uses_json_and_sys_and_opens_nothing():
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    imports = {a.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert imports == {"json", "sys"}
    assert not calls & {"open", "eval", "exec", "__import__", "compile"}


def test_running_it_writes_nothing(tmp_path):
    payload = {"reports": [{"id": "a", "text": "broken"}], "results": []}
    done = subprocess.run([sys.executable, "-I", str(SCRIPT)], input=json.dumps(payload), capture_output=True,
                          text=True, cwd=tmp_path, timeout=30)
    assert done.returncode == 1 and "ids must match" in done.stdout
    assert list(tmp_path.iterdir()) == []


def test_bad_input_gives_an_actionable_message():
    done = subprocess.run([sys.executable, "-I", str(SCRIPT)], input="not json", capture_output=True,
                          text=True, timeout=30)
    assert done.returncode == 2 and '"reports"' in done.stdout


def test_only_reading_and_this_script_are_pre_approved():
    head = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
    assert "allowed-tools: Read Bash(python scripts/validate_records.py:*)\n" in head
