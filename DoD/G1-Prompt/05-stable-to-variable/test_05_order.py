import os

from g1.render import render


def positions(text, tags):
    return [text.index(f"<{t}>") for t in tags]


def common_prefix(a, b):
    return os.path.commonprefix([a, b])


def test_triage_order():
    text, _ = render("triage", 2, reports=[{"id": "r1", "text": "x"}])
    order = positions(text, ["role", "instructions", "context", "examples", "reports", "output_format"])
    assert order == sorted(order)


def test_triage_prefix_is_stable():
    a, _ = render("triage", 2, reports=[{"id": "r1", "text": "first"}])
    b, _ = render("triage", 2, reports=[{"id": "z9", "text": "second"}])
    prefix = common_prefix(a, b)
    assert "</examples>" in prefix
    print(f"\ntriage: {len(prefix)} of {len(a)} characters are a shared prefix")


def test_documents_first_and_question_last():
    docs = [{"id": "D1", "source": "a.md", "text": "policy " * 50}]
    a, _ = render("policy_qa", 2, documents=docs, questions=[{"id": "q1", "text": "first?"}])
    b, _ = render("policy_qa", 2, documents=docs, questions=[{"id": "q2", "text": "second?"}])
    assert a.startswith("<documents>")
    assert a.rstrip().endswith("</questions>")
    prefix = common_prefix(a, b)
    assert "</output_format>" in prefix
    print(f"\npolicy_qa: {len(prefix)} of {len(a)} characters are a shared prefix")
