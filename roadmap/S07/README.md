# S07 · Skill distribution & lifecycle

Skill được quản lý như mã: có chủ, phiên bản, changelog, và thay đổi đi qua pull request.

| | |
|---|---|
| Skill | [add-eval-case/SKILL.md](add-eval-case/SKILL.md) |
| Người phụ trách | `metadata.owner: n0aHVN` |
| Phiên bản trên `main` | `metadata.version: 1.0.0` |
| Changelog, chính sách ngừng dùng | [add-eval-case/CHANGELOG.md](add-eval-case/CHANGELOG.md) |
| Kết quả đánh giá của bản phát hành | [evaluation/](evaluation/) |

Bản 1.1.0 (mô tả viết lại) được đề xuất bằng pull request, kèm changelog và kết quả đánh giá.

## Cài đặt

Chép thư mục `add-eval-case` vào `.claude/skills/` của dự án.

## Kiểm tra

```powershell
python -m pytest test_s07.py
```

## Giới hạn

Pull request chưa có người duyệt cho đến khi mentor xem.

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
