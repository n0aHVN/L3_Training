# S06 · Skill instructions: workflows & feedback loops

[SKILL.md](add-eval-case/SKILL.md) có:

- checklist 6 bước theo thứ tự;
- điểm ra quyết định: chọn task, người dùng đưa bản nháp hay chưa, `tuning` hay `holdout`;
- vòng **kiểm rồi sửa, tối đa 3 lần**, quá 3 lần thì dừng và hỏi;
- mẫu (`assets/draft.json`) và một ví dụ input → output.

## Log một lần chạy có vòng sửa lỗi

[log.md](log.md) (bản gốc: [log.json](log.json)), model `anthropic/claude-haiku-5.5`:

1. Nạp skill.
2. `check_case.py` báo **3 lỗi**: id đã dùng, `split` sai, `answerable` mâu thuẫn với `DENY`.
3. Model sửa đúng 3 chỗ, kiểm lại: `OK`.
4. `add_case.py` thêm ca `route-cancel-all-meetings`.

Bản nháp đầu vào **cố ý sai** để vòng lặp có việc làm. Giới hạn 3 vòng nằm trong hướng dẫn, host không tự chặn; lần
chạy này chỉ cần 1 vòng sửa nên chưa thử nhánh "dừng sau 3 vòng".

## Kiểm tra

```powershell
python -m pytest test_s06.py
```

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
