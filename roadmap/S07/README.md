# S07 · Skill distribution & lifecycle

Skill được quản lý như mã: có chủ, phiên bản, changelog, và thay đổi đi qua pull request.

| | |
|---|---|
| Skill | [add-eval-case/SKILL.md](add-eval-case/SKILL.md) |
| Người phụ trách | `metadata.owner: n0aHVN` |
| Phiên bản | `metadata.version: 1.1.0` (1.0.0 ngừng dùng khi bản này được gộp) |
| Changelog, chính sách ngừng dùng | [add-eval-case/CHANGELOG.md](add-eval-case/CHANGELOG.md) |
| Kết quả đánh giá của bản phát hành | [evaluation/](evaluation/) |

Bản 1.1.0 viết lại mô tả. Định tuyến không đổi so với 1.0.0 (precision và recall đều 1,0), không đo được cải thiện.

## Cài đặt

Chép thư mục `add-eval-case` vào `.claude/skills/` của dự án.

## Kiểm tra

```powershell
python -m pytest test_s07.py
```

## Giới hạn

Pull request chưa có người duyệt cho đến khi mentor xem.

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
