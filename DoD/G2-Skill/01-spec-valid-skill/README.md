# Mục 1 · Thư mục skill đúng chuẩn (S01)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [bug-report-triage/](bug-report-triage), [SKILL.md](bug-report-triage/SKILL.md), [check_spec.py](check_spec.py)

Skill `bug-report-triage` biến phản ánh của khách thành bản ghi triage cho bug tracker.

| Luật | Giá trị |
|---|---|
| Tên 1–64 ký tự, chữ thường, số, gạch nối đơn | `bug-report-triage` |
| Tên trùng tên thư mục | Có |
| `description` từ 1 đến 1.024 ký tự, nói làm gì và khi nào dùng | Có, kèm "not for" |
| Thân file | Workflow, bản ghi, vòng kiểm tra, output |

**Kiểm chứng:** `python check_spec.py` và `test_01_spec.py` (gồm tên sai, tên lệch thư mục, mô tả quá dài).

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python check_spec.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
