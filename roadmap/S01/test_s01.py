import re
from pathlib import Path

SKILL = Path(__file__).resolve().parent / "add-eval-case"
TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
HEAD, BODY = TEXT.split("---\n", 2)[1:]
FIELDS = dict(line.split(": ", 1) for line in HEAD.splitlines() if ": " in line and not line.startswith(" "))


def test_name_follows_the_spec_and_equals_the_folder():
    name = FIELDS["name"]
    assert name == SKILL.name and 1 <= len(name) <= 64
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)


def test_description_says_what_and_when():
    description = FIELDS["description"]
    assert 0 < len(description) <= 1024
    assert description.startswith("Adds ") and "Use when" in description and "Not for" in description


def test_linked_files_exist_and_the_body_stays_small():
    for path in re.findall(r"(?:scripts|assets)/[\w-]+\.(?:py|json)", BODY):
        assert (SKILL / path).is_file(), path
    for task in ("email", "route", "question"):
        assert (SKILL / "references" / f"{task}.md").is_file()
    assert len(TEXT.splitlines()) < 500
