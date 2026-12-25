from pathlib import Path

import pytest

from check_spec import errors

SKILL = Path(__file__).parent / "bug-report-triage"


def test_the_skill_folder_is_valid():
    assert errors(SKILL) == []


def test_links_in_the_body_exist():
    for relative in ("references/conventions.md", "scripts/validate_records.py"):
        assert relative in (SKILL / "SKILL.md").read_text(encoding="utf-8")
        assert (SKILL / relative).is_file()


@pytest.mark.parametrize("name", ["Bug-Triage", "-triage", "triage-", "bug--triage", "a" * 65])
def test_a_bad_name_is_rejected(tmp_path, name):
    folder = tmp_path / name
    folder.mkdir()
    (folder / "SKILL.md").write_text(f"---\nname: {name}\ndescription: x\n---\nbody\n", encoding="utf-8")
    assert errors(folder)


def test_a_folder_name_mismatch_and_a_long_description_are_rejected(tmp_path):
    folder = tmp_path / "other"
    folder.mkdir()
    (folder / "SKILL.md").write_text(f"---\nname: skill\ndescription: {'x' * 1025}\n---\nbody\n", encoding="utf-8")
    assert len(errors(folder)) == 2
