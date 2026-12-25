import json
from pathlib import Path

import score
from score import verified

DOCS = {"D1": "Sale items can be returned within 14 days of delivery."}


def test_real_quote_is_kept():
    assert verified({"quotes": [{"doc": "D1", "quote": "within 14 days"}]}, DOCS)


def test_changed_missing_or_wrong_source_quote_is_retracted():
    assert not verified({"quotes": [{"doc": "D1", "quote": "within 60 days"}]}, DOCS)
    assert not verified({"quotes": []}, DOCS)
    assert not verified({"quotes": [{"doc": "D9", "quote": "within 14 days"}]}, DOCS)


def test_the_published_numbers_come_from_the_saved_outputs():
    saved = json.loads((Path(__file__).parent / "results.json").read_text(encoding="utf-8"))
    assert score.results() == saved
