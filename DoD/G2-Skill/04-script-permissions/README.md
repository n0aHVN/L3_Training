# Mục 4 · Quyền và bậc tự do của script (S05)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [validate_records.py](bug-report-triage/scripts/validate_records.py), [SKILL.md](bug-report-triage/SKILL.md), [test_04_permissions.py](test_04_permissions.py)

Skill có đúng một script.

| | `scripts/validate_records.py` |
|---|---|
| Việc làm | Kiểm tra bản ghi, in `OK` hoặc từng lỗi |
| Đọc | Chỉ standard input |
| Ghi | Chỉ standard output |
| File, mạng, lệnh con | Không |
| Thư viện | `json`, `sys` |
| Quyền cần cấp | `Read` và `Bash(python scripts/validate_records.py:*)`, ghi trong `allowed-tools` |
| Bậc tự do | **Thấp:** chạy đúng lệnh đã ghi, không sửa script |
| Khi lỗi | Đổi input và chạy lại tối đa 2 lần, rồi báo chưa kiểm tra được |

Bậc tự do của phần còn lại: việc phân loại là phán đoán nên để **cao** (hướng dẫn bằng văn bản), tên component để **thấp** (danh sách đóng).

**Giới hạn:** `allowed-tools` còn thử nghiệm, tuỳ client. Phê duyệt của người review (cổng ra của module) chưa có.

**Kiểm chứng:** test đọc cây cú pháp của script, chạy nó trong thư mục trống để chắc không ghi file, và thử input hỏng.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
