# Mục 6 · Định hình tool cho agent (AG 04, PE 11)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [tools.py](tools.py), [store.py](store.py), [service.py](service.py), [runs/design.json](runs/design.json), [test_06_design.py](test_06_design.py)

| Yêu cầu | Cách làm | Xem trong `runs/design.json` |
|---|---|---|
| Một tool cho một ý định | Tìm, đọc, tạo, comment, đổi trạng thái, xoá; không có tool "làm mọi thứ" | `toolsets` |
| Output phân trang | `limit` 1–20 (mặc định 5), `next_cursor`, `total_matches` | `page_1`, `page_2` |
| Output được cắt | Mô tả cắt ở 600 ký tự và ghi còn bao nhiêu; tiêu đề 80; 3 comment mới nhất | `long_issue` |
| Id đọc được | `BUG-104`; cursor cũng là id | mọi kết quả |
| Idempotency key cho mọi lệnh ghi | Bắt buộc trong schema. Cùng key, cùng dữ liệu: trả lại kết quả cũ. Cùng key, khác dữ liệu: lỗi | `write`, `same_write_retried`, `same_key_other_text` |
| Chỉ đưa tool cần cho việc | `read`: 2 tool chỉ đọc. `triage`: 5 tool. `issue_delete` không đưa cho việc nào | `toolsets`, `never_offered` |

**Giới hạn:** sổ idempotency nằm trong bộ nhớ, mất khi server khởi động lại. Key do model đặt; hệ thống thật nên để host sinh key theo từng ý định.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python demo_design.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
