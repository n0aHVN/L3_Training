from g1.score import verified

DOCS = {"D1": "Sale items can be returned within 14 days of delivery."}


def test_real_quote_is_kept():
    assert verified({"quotes": [{"doc": "D1", "quote": "within 14 days"}]}, DOCS)


def test_changed_missing_or_wrong_source_quote_is_retracted():
    assert not verified({"quotes": [{"doc": "D1", "quote": "within 60 days"}]}, DOCS)
    assert not verified({"quotes": []}, DOCS)
    assert not verified({"quotes": [{"doc": "D9", "quote": "within 14 days"}]}, DOCS)
