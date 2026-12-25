"""Lint for the current production prompts."""
import re
from pathlib import Path

import pytest

PROMPTS = Path(__file__).parent / "prompts"
CURRENT = ["triage.v2.j2", "policy_qa.v2.j2", "sla_credit.v1.j2"]
ALLOWED_CAPS = {"JSON", "EUR", "QA", "API", "PDF"}


@pytest.fixture(params=CURRENT)
def text(request):
    return (PROMPTS / request.param).read_text(encoding="utf-8")


def test_states_reader_and_purpose(text):
    assert "Reader:" in text and "Purpose:" in text


def test_says_what_to_do_when_data_is_missing(text):
    assert re.search(r"cannot_extract|insufficient_evidence|write unknown", text)


def test_no_shouted_rules(text):
    assert set(re.findall(r"\b[A-Z]{3,}\b", text)) <= ALLOWED_CAPS


@pytest.mark.parametrize("name", CURRENT[:2])
def test_every_numbered_rule_has_a_reason(name):
    block = re.search(r"<instructions>(.*?)</instructions>", (PROMPTS / name).read_text(encoding="utf-8"), re.S)[1]
    rules = re.findall(r"^\d\. .*$", block, re.M)
    without = [r for r in rules if "because" not in r]
    assert rules and without == []
