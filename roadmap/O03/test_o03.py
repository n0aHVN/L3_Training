"""The loop, the code checks and the agreement numbers, tested without a model."""
import json
from pathlib import Path

import pytest

import calibrate
from calibrate import agreement
from cases import CASES
from review_loop import RUBRIC, answer_key, code_problems, evaluate, improve

ROOT = Path(__file__).resolve().parent
CASE = CASES[0]
GOOD = "Quyết định: CHẶN. jwt 2.8 có lỗ hổng [S1]. Test đạt [T1]. p95 480 ms gần ngưỡng 500 ms [P1]. Nâng jwt lên 2.9."


# Run the loop with a fixed list of scores. The draft of each round carries its number in the wording.
def run(*scores, drafts=None):
    seen, left = [], list(scores)

    def write(case, best):
        seen.append(best and best["round"])
        return (drafts or [f"{GOOD}{' Gấp.' * n}" for n in range(5)])[len(seen) - 1], 10

    def judge(case, draft):
        return {"score": left.pop(0), "scores": {}, "tokens": 5}
    return improve(write, judge, CASE), seen


def test_it_stops_at_once_when_the_draft_passes():
    result, _ = run(4.8)
    assert result["status"] == "passed" and len(result["rounds"]) == 1 and not result["needs_person"]


def test_it_never_runs_more_than_three_rounds_and_asks_for_a_person():
    result, _ = run(2, 3, 4, 5)
    assert len(result["rounds"]) == 3 and result["status"] == "round_limit" and result["needs_person"]


def test_a_worse_revision_stops_the_loop_and_the_best_version_is_returned():
    result, _ = run(4, 3)
    assert result["status"] == "no_improvement" and result["best_round"] == 1
    assert result["best"] == result["rounds"][0]["draft"]


def test_a_revision_starts_from_the_best_version():
    assert run(2, 3, 4)[1] == [None, 1, 2]


def test_a_draft_that_fails_the_code_checks_costs_no_evaluator_call():
    result, _ = run(5, drafts=["Tốt rồi.", GOOD])
    assert result["rounds"][0]["score"] == 0 and result["rounds"][0]["tokens"] == 10 and result["status"] == "passed"


def test_an_unreadable_evaluator_is_not_a_pass():
    result, _ = run(None)
    assert result["status"] == "evaluator_failed" and result["needs_person"]


@pytest.mark.parametrize("draft, problem", [
    ("jwt có lỗ hổng [S1].", "Dòng đầu"), ("Quyết định: CHẶN. Lý do [S1] [S7].", "không tồn tại"),
    ("Quyết định: CHẶN. Test đạt [T1].", "Chưa nhắc tới S1"), ("Quyết định: CHẶN. 99 lỗ hổng [S1].", "Con số"),
    (GOOD + " từ" * 90, "tối đa")])
def test_code_checks_find_each_problem(draft, problem):
    assert any(problem in p for p in code_problems(draft, CASE)) and code_problems(GOOD, CASE) == []


def test_a_wrong_decision_fails_even_when_the_model_gives_full_marks():
    full = json.dumps({n: {"score": 5, "reason": "đạt"} for n in ("grounded", "complete", "clear")})
    reply = {"content": [{"type": "text", "text": full}], "usage": {}}
    labels = {"T1": "ok", "S1": "blocker", "P1": "warning"}
    wrong = evaluate(lambda b, t: reply, "m", CASE, GOOD.replace("CHẶN", "PHÁT HÀNH"), labels)
    assert wrong["score"] < RUBRIC["threshold"] <= evaluate(lambda b, t: reply, "m", CASE, GOOD, labels)["score"]


def test_the_evaluator_does_not_see_the_generators_prompt():
    asked = []
    evaluate(lambda b, t: asked.append(b) or {"content": [], "usage": {}}, "m", CASE, GOOD, {"T1": "ok"})
    assert "Bạn viết khuyến nghị" not in json.dumps(asked, ensure_ascii=False) and len(asked[0]["messages"]) == 1


def test_agreement_needs_thirty_human_scores():
    person = {i: 5 if i % 2 else 2 for i in range(1, 31)}
    same = agreement({i: float(s) for i, s in person.items()}, person)
    assert same["same_pass_or_fail"] == 1 and same["kappa"] == 1 and same["evaluator_minus_rater"] == 0
    assert agreement({i: 5.0 for i in person}, person)["passed_by_evaluator_only"] == 15
    with pytest.raises(ValueError):
        agreement({1: 5.0}, {1: 5})


def test_rating_saves_each_answer_and_goes_on_later(tmp_path, monkeypatch):
    monkeypatch.setattr(calibrate, "FOLDER", tmp_path)
    (tmp_path / "to_rate.md").write_text("# Rules\n\n## Bài 1\n\nA\n\n## Bài 2\n\nB\n", encoding="utf-8")
    (tmp_path / "human_ratings.csv").write_text("id,score,note\n1,,\n2,,\n", encoding="utf-8")
    for answers in (["9", "4", "q"], ["2"]):
        calibrate.rate(read=lambda _: answers.pop(0), show=lambda _: None)
    assert calibrate.read_scores("human_ratings.csv") == {1: 4, 2: 2}


def test_the_saved_run_says_what_the_readme_says():
    rows = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["runs"]
    assert (sum(r["key_before"]["decision_right"] for r in rows), sum(r["key_after"]["decision_right"] for r in rows)) == (5, 9)
    assert max(r["rounds"] for r in rows) <= RUBRIC["max_rounds"] and answer_key(GOOD, CASE)["decision_right"]
