"""Owner, version, changelog and the evaluation attached to this release."""
import json
import re
from pathlib import Path

import pytest

HERE = Path(__file__).parent
HEAD = (HERE / "bug-report-triage" / "SKILL.md").read_text(encoding="utf-8").split("---\n")[1]
VERSION = re.search(r'version: "(\d+\.\d+\.\d+)"', HEAD)[1]


def test_the_skill_has_an_owner_and_a_semantic_version():
    assert re.search(r"owner: \S+", HEAD) and VERSION


def test_the_changelog_starts_with_the_current_version():
    changelog = (HERE / "bug-report-triage" / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## (\S+)", changelog, re.M)[1] == VERSION


def test_the_release_has_its_evaluation():
    saved = HERE / f"release-{VERSION}.json"
    if not saved.exists():
        pytest.skip("the release evaluation has not been run yet")
    release = json.loads(saved.read_text(encoding="utf-8"))
    assert release["triggers"]["prompts"] >= 20
    assert release["mean_exact_pct"]["with_skill"] > release["mean_exact_pct"]["baseline"]
