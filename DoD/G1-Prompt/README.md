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

## Mỗi thư mục là một bài nộp độc lập

Mỗi thư mục chứa đủ prompt, dữ liệu, code, output và test của mục đó, không dùng file ở ngoài. Vì vậy một số file (ví dụ `render.py`, `validate.py`) được lặp lại giữa các thư mục. Cách chạy model và giới hạn của số đo ghi trong README của từng mục.

## Chạy lại

```bash
pip install -r requirements.txt
python run_tests.py
```

`run_tests.py` chạy test của từng thư mục một cách riêng rẽ. Chạy `pytest` thẳng từ thư mục này sẽ sai vì các thư mục có module trùng tên.
