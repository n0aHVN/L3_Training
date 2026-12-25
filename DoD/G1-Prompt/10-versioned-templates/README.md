# Mục 10 · Prompt là template có phiên bản

**Bằng chứng:** [prompts/](prompts), [render.py](render.py), [prepare.py](prepare.py), [log lượt chạy](calls.jsonl), 9 prompt đã render trong [runs/](runs), [dữ liệu đầu vào](data)

- Mỗi prompt là một file `<id>.v<số>.j2` trong git.
- Jinja dùng `StrictUndefined`, nên thiếu biến là báo lỗi.
- `autoescape` bật cho mọi biến; biến dài quá 20.000 ký tự bị từ chối. Ngoại lệ duy nhất là `triage_naive.v1.j2`, cố ý tắt escape để làm mốc so sánh cho mục 3.
- Mỗi lượt chạy có một dòng log gồm template id, version, hash của template, hash của prompt, hash của dữ liệu, model và effort.

Log được ghi lúc render prompt, trước khi model chạy. Vì vậy `sla-v1` có trong log dù lượt đó không có output.

Các lượt gọi API ở mục 7 và 9 có log riêng trong thư mục của hai mục đó.

**Kiểm chứng:** `test_10_templates.py` kiểm tra lỗi thiếu biến và escape, rồi render lại cả 9 lượt để so hash với log và với `prompt.txt` đã lưu.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```

`python prepare.py` render lại cả 9 prompt và ghi lại log từ đầu.
