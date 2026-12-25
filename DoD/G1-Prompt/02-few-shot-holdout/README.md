# Mục 2 · Few-shot và holdout không đổi (P02)

**Bằng chứng:** [triage.v1.j2](prompts/triage.v1.j2) (không ví dụ), [triage.v2.j2](prompts/triage.v2.j2) (5 ví dụ), [holdout 12 report kèm đáp án](data/triage_holdout.jsonl), [output 4 lượt](runs), [kết quả](results.json), [code chấm](score.py), [log lượt chạy](calls.jsonl)

5 ví dụ phủ 4 trong 5 nhãn category (thiếu `data`), một ca `cannot_extract`, và đủ S1, S2, S3. Hai prompt chỉ khác nhau phần ví dụ. Holdout không xuất hiện trong prompt và có cùng hash ở mọi lượt.

| Prompt | Lượt | Category | Severity | Component | Đúng cả 3 |
|---|---|---|---|---|---|
| v1 | a | 100% | 100% | 8,3% | 8,3% |
| v1 | b | 100% | 100% | 8,3% | 8,3% |
| v2 | a | 100% | 100% | 91,7% | 91,7% |
| v2 | b | 100% | 100% | 100% | 100% |

**Đọc kết quả:** toàn bộ mức tăng đến từ định dạng `component`. V1 gọi đúng thành phần nhưng viết tự do ("Web checkout"), còn v2 theo quy ước của team (`web/checkout`). V1 không được cho biết quy ước này; ví dụ là nơi duy nhất truyền đạt nó. Category và severity đã đúng 100% từ v1, nên few-shot không cải thiện phần phân loại.

**Lỗi còn lại:** h10 ở lượt a ra `unknown/pdf-export`, đáp án là `unknown/export`.

**Kiểm chứng:** `test_02_few_shot.py` kiểm tra hai prompt chỉ khác phần ví dụ, holdout không nằm trong prompt, và số trong `results.json` tính lại được từ output đã lưu.

## Output trong `runs/` được tạo thế nào

AI agent trong Grok Build soạn và chạy theo yêu cầu của n0aHVN. Prompt, dữ liệu, đáp án và test được chốt trước khi chạy model. Mỗi lượt là một subagent Claude Sonnet 5.6, effort low: nó đọc `prompt.txt` và ghi `output.txt`, và transcript cho thấy không lượt nào mở file khác.

Giới hạn: dữ liệu giả tự soạn, bộ nhỏ, mỗi lượt gộp cả bộ vào một prompt. Subagent có system prompt riêng của Grok Build, nên kết quả có thể khác khi gọi API trực tiếp.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python score.py
```
