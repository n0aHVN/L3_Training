# Mục 5 · Xếp prompt từ ổn định đến biến đổi

**Bằng chứng:** [triage.v2.j2](prompts/triage.v2.j2), [policy_qa.v2.j2](prompts/policy_qa.v2.j2), bản đã render: [triage](runs/triage-v2-a/prompt.txt), [policy_qa](runs/qa-v2/prompt.txt)

- `triage`: role → instructions → context → examples → reports → output_format.
- `policy_qa`: tài liệu dài đứng đầu, câu hỏi đứng cuối. Bộ tài liệu dùng chung cho mọi câu hỏi nên vẫn thuộc phần ổn định.

**Kiểm chứng:** `test_05_order.py` render hai lần với dữ liệu khác nhau và đo phần đầu giống hệt. Phần này kéo dài hết `examples` ở `triage` và hết `output_format` ở `policy_qa`. Chạy `python -m pytest -s` để xem số ký tự.

**Chưa đo:** tỷ lệ cache hit thật, vì cần gọi API trực tiếp. Prompt ở đây ngắn, và nhà cung cấp thường chỉ cache từ một độ dài tối thiểu.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```
