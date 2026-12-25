# Mục 1 · Tách instructions, context, data và output contract (P01)

**Bằng chứng:** [prompts/triage.v2.j2](../prompts/triage.v2.j2)

- Mỗi phần có thẻ XML riêng: `role`, `instructions`, `context`, `examples`, `reports`, `output_format`.
- Report của khách nằm trong `<report id="...">` và được escape, nên nội dung không thể tự đóng thẻ.
- Output contract nêu đủ 7 trường, giá trị được phép và yêu cầu trả JSON thuần.

**Kiểm chứng:** `test_01_structure.py` kiểm tra mỗi thẻ xuất hiện đúng một lần, contract đủ trường và dữ liệu độc hại ở lại trong thẻ. Cả 4 lượt chạy triage cho output hợp lệ schema 100%.
