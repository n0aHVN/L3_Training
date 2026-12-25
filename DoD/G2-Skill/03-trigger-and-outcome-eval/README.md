# Mục 3 · Trigger test và so với baseline (S03, S04)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [24 prompt có nhãn](data/triggers.json), [12 report kèm đáp án](data/triage_holdout.jsonl), [evaluate.py](evaluate.py), [agent.py](agent.py), [SKILL.md](bug-report-triage/SKILL.md), [catalog/](catalog)

**Trigger:** 12 prompt nên kích hoạt, 12 không nên (có ca gần giống: review PR, viết test case, hỏi chính sách). Ngưỡng đặt trước khi chạy: precision và recall từ 0,9.

**Outcome:** cùng 12 report, mỗi nhánh 2 lượt. Cả hai nhánh nhận cùng đề bài, cùng tên trường và giá trị cho phép. Nhánh có skill thêm quy ước của team và script kiểm tra. Chấm bằng code: đúng cả category, severity và component.

**Giới hạn:** prompt trigger do cùng người viết `description` soạn, nên kết quả có thể lạc quan. Danh sách `area` trong quy ước gồm mọi area của bộ report, vì đó là danh mục đóng của team. Bộ dữ liệu nhỏ và đã dùng ở G1. Host là `agent.py` tự viết, không phải Claude Code.

## Kết quả

Model: `upstage/solar-mini-4-5` qua OpenRouter, ngày 26/12/2026, không bật reasoning. File: [results.json](results.json), response gốc trong [runs/](runs).

**Trigger (24 prompt):** precision 1, recall 0,917, qua ngưỡng 0,9. Trượt một prompt, `t05` ("File these user complaints into the bug tracker format"): model hỏi xin nội dung phản ánh mà chưa nạp skill. Vẫn tính là trượt.

**Outcome (12 report):**

| Nhánh | Category | Severity | Component | Đúng cả 3 |
|---|---|---|---|---|
| Không skill, lượt a | 100% | 100% | 8,3% | 8,3% |
| Không skill, lượt b | 100% | 100% | 8,3% | 8,3% |
| Có skill, lượt a | 100% | 100% | 100% | 100% |
| Có skill, lượt b | 100% | 100% | 100% | 100% |

**Đọc kết quả:** toàn bộ mức tăng đến từ `component`. Không có skill, model viết tự do ("web checkout"); có skill, nó theo quy ước `web/checkout` của team. Category và severity đã đúng 100% từ baseline. Nếu đề bài của baseline cũng nêu quy ước thì chênh lệch có thể mất: cái đo được ở đây là giá trị của skill khi mang kiến thức của team. Cả hai lượt có skill đều chạy script kiểm tra một lần và được `OK` ngay.

**Kiểm chứng:** `test_03_eval.py` dùng model giả; `test_03_published.py` tính lại `results.json` từ response đã lưu.

`python evaluate.py` chỉ gọi model khi thiếu response đã lưu. Gọi model cần `OPENROUTER_MODEL` và `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` (không commit).

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python evaluate.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
