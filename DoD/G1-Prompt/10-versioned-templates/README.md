# Mục 10 · Prompt là template có phiên bản

**Bằng chứng:** [prompts/](../prompts), [g1/render.py](../g1/render.py), [calls.jsonl](calls.jsonl)

- Mỗi prompt là một file `<id>.v<số>.j2` trong git.
- Jinja dùng `StrictUndefined`, nên thiếu biến là báo lỗi.
- `autoescape` bật cho mọi biến; biến dài quá 20.000 ký tự bị từ chối. Ngoại lệ duy nhất là `triage_naive.v1.j2`, cố ý tắt escape để làm mốc so sánh cho mục 3.
- Mỗi lượt chạy có một dòng log gồm template id, version, hash của template, hash của prompt, hash của dữ liệu, model và effort.

Log được ghi lúc render prompt, trước khi model chạy. Vì vậy `sla-v1` có trong log dù lượt đó không có output.

**Kiểm chứng:** `test_10_templates.py` kiểm tra lỗi thiếu biến và escape, rồi render lại cả 9 lượt để so hash với log và với `prompt.txt` đã lưu.
