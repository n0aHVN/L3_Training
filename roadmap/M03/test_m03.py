"""No model is called: the proposals are written here, git and the shared tests are real."""
import json
from pathlib import Path

from reconcile import decide, reconcile
from workers import propose, safe

ROOT = Path(__file__).resolve().parent
RECORDED = json.loads((ROOT / "project" / "recorded_response.json").read_text(encoding="utf-8"))
SERVER = "def price_response(p):\n    return {'id': p['id'], 'amount': %s}\n"
CODE = {("server", "dollars"): SERVER % "float(p['price'])",
        ("server", "cents"): SERVER % "round(float(p['price']) * 100)",
        ("client", "cents"): "def show_price(r):\n    return f\"${r['amount'] / 100:.2f}\"\n"}


def proposal(name, unit, code=None):
    return {"worker": name, "file": f"{name}.py", "source": f"{name}.txt", "ok": True, "tokens": 0, "unit": unit,
            "quote": "q", "code": code or CODE[name, unit]}


def test_three_kinds_of_conflict_then_a_decision_and_a_clean_merge(tmp_path):
    asked = []

    def ask(name, decision="", source=""):
        asked.append((name, bool(decision)))
        return proposal(name, "cents" if decision or name == "client" else "dollars")

    report = reconcile(ask, tmp_path / "repo")
    assert {c["kind"] for c in report["conflicts"]} == {"factual", "textual", "semantic"}
    assert report["decision"]["unit"] == "cents" and report["decision"]["reason"]
    assert report["status"] == "merged, shared tests pass" and asked.count(("server", True)) == 1


def test_a_bad_merge_is_rolled_back(tmp_path):
    broken = "def show_price(r):\n    return 'free'\n"
    report = reconcile(lambda name, *_: proposal(name, "cents", broken if name == "client" else None), tmp_path / "repo")
    assert report["status"].startswith("rolled back")
    assert "NotImplementedError" in (tmp_path / "repo" / "client.py").read_text(encoding="utf-8")


def test_no_agreement_with_the_evidence_goes_to_a_person():
    odd = {**RECORDED, "response": {"id": 7, "amount": 99}}
    assert decide([proposal("server", "dollars"), proposal("client", "cents")], odd)["unit"] is None


def test_a_claim_with_an_invented_quote_or_unsafe_code_is_not_accepted():
    def accepted(quote, code):
        text = json.dumps({"unit": "cents", "quote": quote, "code": code})
        return propose(lambda b, t: {"stop_reason": "end_turn", "content": [{"type": "text", "text": text}]}, "m",
                       "client", [])["ok"]
    real = "The field amount is a whole number in cents, for example 1250."
    assert accepted(real, CODE["client", "cents"]) and not accepted("It is in euros.", CODE["client", "cents"])
    assert not accepted(real, "import os\n") and not safe("open('x')")


def test_the_saved_log_has_a_decision_with_evidence():
    log = json.loads((ROOT / "conflict_log.json").read_text(encoding="utf-8"))
    assert log["conflicts"] and log["decision"]["evidence"] and log["shared_tests_failing"] == []
