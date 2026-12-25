# G1 · Prompting

Bằng chứng cho 10 mục DoD của module Prompting. Ba prompt dùng xuyên suốt: phân loại bug report (`triage`), trả lời câu hỏi theo chính sách (`policy_qa`) và tính tiền đền bù SLA (`sla_credit`). Dữ liệu là dữ liệu giả, tự soạn.

| Mục | Thư mục | Tự đánh giá |
|---|---|---|
| 1 | [01-prompt-structure](01-prompt-structure) | Đạt |
| 2 | [02-few-shot-holdout](02-few-shot-holdout) | Đạt |
| 3 | [03-injection-matrix](03-injection-matrix) | Đạt |
| 4 | [04-schema-validation](04-schema-validation) | Đạt |
| 5 | [05-stable-to-variable](05-stable-to-variable) | Đạt |
| 6 | [06-clear-instructions](06-clear-instructions) | Đạt |
| 7 | [07-structured-output](07-structured-output) | Đạt |
| 8 | [08-reduce-hallucination](08-reduce-hallucination) | Đạt |
| 9 | [09-reasoning-effort](09-reasoning-effort) | Một phần: đã sweep, nhưng các mức effort chưa khác nhau rõ |
| 10 | [10-versioned-templates](10-versioned-templates) | Đạt |

## Cách làm

Bài do AI agent trong Grok Build soạn và chạy theo yêu cầu của n0aHVN. Trình tự:

1. Đọc tiêu chí từng mục và các bài PE được gắn kèm.
2. Viết prompt, dữ liệu, đáp án và test. Chốt đáp án trước khi chạy model.
3. Render prompt bằng `g1/prepare.py`, lưu vào `runs/<tên>/prompt.txt` và ghi log.
4. Mỗi lượt chạy là một subagent Claude Sonnet 5.6, effort low. Nó đọc `prompt.txt` và ghi `output.txt`. Transcript cho thấy không lượt nào mở file khác.
5. Chấm bằng code với `g1/score.py`, kết quả ở [runs/results.json](runs/results.json).

Mục 7 và 9 làm sau: AI agent Claude Code viết script và gọi model qua OpenRouter (`upstage/solar-mini-4-5`), theo yêu cầu của n0aHVN. Số của hai mục này không so trực tiếp với các lượt ở trên.

## Giới hạn của số đo

- Bộ dữ liệu nhỏ (12 report, 10 tấn công, 12 câu hỏi) và mỗi lượt gộp cả bộ vào một prompt.
- Subagent có system prompt riêng của Grok Build, nên kết quả có thể khác khi gọi API trực tiếp.
- Sau khi xem output, bộ chấm QA được sửa một lần để "12-month" được tính như "12 months". Thay đổi này áp dụng cho cả hai phiên bản prompt.

## Chạy lại

```bash
pip install -r requirements.txt
python -m pytest -q
python -m g1.score
```

`python -m g1.prepare` render lại prompt và ghi lại log từ đầu.

`07-structured-output/send.py` và `09-reasoning-effort/sweep.py` chỉ gọi model khi thiếu response đã lưu. Khi đó cần `OPENROUTER_MODEL` và `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` ở gốc repo (file này không được commit).
