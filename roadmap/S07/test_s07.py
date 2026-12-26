import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "add-eval-case"
HEAD = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
VERSION = re.search(r'version: "(\d+\.\d+\.\d+)"', HEAD).group(1)


def test_owner_version_and_changelog_agree():
    assert re.search(r"owner: \S+", HEAD)
    log = (SKILL / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.findall(r"^## (\S+)", log, re.M)[0] == VERSION


def test_the_release_has_its_evaluation():
    result = json.loads((ROOT / "evaluation" / f"trigger-{VERSION}.json").read_text(encoding="utf-8"))
    assert result["summary"]["precision"] is not None and result["summary"]["recall"] is not None
