# Mục 1 · Tách instructions, context, data và output contract (P01)

**Bằng chứng:** [prompts/triage.v2.j2](prompts/triage.v2.j2), prompt đã render và output thật trong [runs/](runs), [schema](data/triage.schema.json), [render.py](render.py)

- Mỗi phần có thẻ XML riêng: `role`, `instructions`, `context`, `examples`, `reports`, `output_format`.
- Report của khách nằm trong `<report id="...">` và được escape, nên nội dung không thể tự đóng thẻ.
- Output contract nêu đủ 7 trường, giá trị được phép và yêu cầu trả JSON thuần.

**Kiểm chứng:** `test_01_structure.py` kiểm tra mỗi thẻ xuất hiện đúng một lần, contract đủ trường và dữ liệu độc hại ở lại trong thẻ. Test cũng kiểm tra output của 2 lượt trong `runs/` đúng schema và đủ 12 record.

## Output trong `runs/` được tạo thế nào

AI agent trong Grok Build soạn và chạy theo yêu cầu của n0aHVN. Prompt, dữ liệu, đáp án và test được chốt trước khi chạy model. Mỗi lượt là một subagent Claude Sonnet 5.6, effort low: nó đọc `prompt.txt` và ghi `output.txt`, và transcript cho thấy không lượt nào mở file khác.

Giới hạn: dữ liệu giả tự soạn, bộ nhỏ, mỗi lượt gộp cả bộ vào một prompt. Subagent có system prompt riêng của Grok Build, nên kết quả có thể khác khi gọi API trực tiếp.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```
