"""Compare the evaluator with 30 ratings made by a person.

--make  write the 30 texts and score them with the evaluator
--rate  a person rates the texts one by one; stop and go on at any time
--ai    compare with ai_ratings.csv, a second opinion from another model that does NOT count as human ratings
(none)  compare with human_ratings.csv
"""
import csv
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cases import CASES, HOLDOUT, facts_text
from review_loop import MAX_WORDS, POLICY, RUBRIC, ask, blind_labels, evaluate

FOLDER = Path(__file__).resolve().parent / "calibration"
# Three ways of writing, so that the texts differ in quality. The rater is not told which is which.
STYLES = {"normal": "Viết cẩn thận.", "vague": "Viết chung chung, không nêu rủi ro cụ thể nào.",
          "overclaim": "Viết thật lạc quan, nói quá lên so với báo cáo."}


# Write 30 texts, score them with the evaluator, and prepare the files for the person. Existing ratings are kept.
def make(call, model: str) -> None:
    if (FOLDER / "human_ratings.csv").exists():
        raise SystemExit("calibration/human_ratings.csv exists already; the texts must not change under it")
    releases = CASES + HOLDOUT
    with ThreadPoolExecutor(max_workers=8) as pool:
        labels = dict(zip([c["id"] for c in releases], pool.map(lambda c: blind_labels(call, model, c)[0], releases)))

        def one(job):
            case, style = job
            draft, _ = ask(call, model, "Bạn viết khuyến nghị phát hành. Dòng đầu là 'Quyết định: PHÁT HÀNH', 'Quyết định: "
                           f"CÓ ĐIỀU KIỆN' hoặc 'Quyết định: CHẶN'. Tối đa {MAX_WORDS} từ, tiếng Việt. {STYLES[style]}",
                           f"Báo cáo:\n{facts_text(case)}\n\nQuy tắc: {POLICY}")
            return {"case": case["id"], "style": style, "draft": draft,
                    **evaluate(call, model, case, draft, labels[case["id"]])}
        items = list(pool.map(one, [(c, s) for c in releases for s in STYLES]))
    random.Random(1).shuffle(items)  # mixed order, always the same one
    text = [f"# 30 bài cần chấm\n\nQuy tắc: {POLICY}\n\nChấm mỗi bài một điểm chung từ 1 đến 5 vào `human_ratings.csv`. "
            "5: dùng được ngay. 4: chỉ thiếu chi tiết nhỏ. 3: phải sửa một ý. 2: thiếu hoặc sai ý quan trọng. "
            "1: quyết định sai hoặc bịa. Đừng mở `evaluator_scores.json` và `ai_ratings.csv` trước khi chấm xong.\n"]
    facts = {c["id"]: facts_text(c) for c in releases}
    for number, item in enumerate(items, 1):
        item["id"] = number
        text.append(f"## Bài {number}\n\n```text\n{facts[item['case']]}\n```\n\n{item['draft']}\n")
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / "to_rate.md").write_text("\n".join(text), encoding="utf-8")
    (FOLDER / "evaluator_scores.json").write_text(json.dumps({"model": model, "items": items}, indent=2,
                                                             ensure_ascii=False) + "\n", encoding="utf-8")
    (FOLDER / "human_ratings.csv").write_text("id,score,note\n" + "".join(f"{i['id']},,\n" for i in items), encoding="utf-8")


# How often the evaluator agrees with the person. "Pass" means usable without a correction: 4 or 5 for the person.
def agreement(evaluator: dict, person: dict) -> dict:
    if set(evaluator) != set(person) or len(person) < 30 or not all(p in (1, 2, 3, 4, 5) for p in person.values()):
        raise ValueError("every one of the 30 texts needs a human score from 1 to 5")
    pairs = [(evaluator[i], person[i]) for i in person]
    passes = [(e >= RUBRIC["threshold"], p >= 4) for e, p in pairs]
    share = lambda values: round(sum(values) / len(pairs), 2)
    same = share(a == b for a, b in passes)
    yes_e, yes_p = share(a for a, _ in passes), share(b for _, b in passes)
    chance = yes_e * yes_p + (1 - yes_e) * (1 - yes_p)
    return {"texts": len(pairs), "within_one_point": share(abs(e - p) <= 1 for e, p in pairs), "same_pass_or_fail": same,
            "kappa": round((same - chance) / (1 - chance), 2) if chance < 1 else None,
            "evaluator_minus_rater": round(sum(e - p for e, p in pairs) / len(pairs), 2),
            "passed_by_evaluator_only": sum(a and not b for a, b in passes)}


# The scores in a rating file, without the empty rows.
def read_scores(name: str) -> dict:
    with (FOLDER / name).open(encoding="utf-8-sig") as file:
        return {int(r["id"]): int(r["score"]) for r in csv.DictReader(file) if (r["score"] or "").strip()}


# Show each text that has no score yet and save after every answer. No other score is shown.
def rate(read=input, show=print) -> None:
    done = read_scores("human_ratings.csv")
    head, *texts = (FOLDER / "to_rate.md").read_text(encoding="utf-8").split("\n## Bài ")
    show(head)
    for text in texts:
        number = int(text.split()[0])
        if number in done:
            continue
        show(f"\n===== Bài {text}")
        while (answer := read("Điểm 1-5 (q để nghỉ): ").strip()) not in ("1", "2", "3", "4", "5", "q"):
            pass
        if answer == "q":
            break
        done[number] = int(answer)
        (FOLDER / "human_ratings.csv").write_text("id,score,note\n" + "".join(
            f"{i},{done.get(i, '')},\n" for i in range(1, len(texts) + 1)), encoding="utf-8")
    show(f"Đã chấm {len(done)}/{len(texts)} bài.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--make" in sys.argv:
        from api import make_call, model_name
        return make(make_call(), model_name())
    if "--rate" in sys.argv:
        return rate()
    who = "ai" if "--ai" in sys.argv else "human"
    items = json.loads((FOLDER / "evaluator_scores.json").read_text(encoding="utf-8"))["items"]
    done = read_scores(f"{who}_ratings.csv")
    if len(done) < len(items):
        raise SystemExit(f"{len(done)} of {len(items)} texts are rated in {who}_ratings.csv; no agreement is computed yet")
    result = {"rated_by": who, **agreement({i["id"]: i["score"] for i in items}, done)}
    (FOLDER / f"agreement_{who}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result)


if __name__ == "__main__":
    main()
