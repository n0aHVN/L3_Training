# S01 · Agent Skill anatomy

Skill [`add-eval-case`](add-eval-case/SKILL.md) đóng gói một việc lặp lại trong Mock Project: **thêm một ca có nhãn vào
bộ đánh giá cố định** (`evaluation/cases/email.json`, `route.json`, `question.json`).

## Vì sao việc này đáng làm skill

Mỗi ca phải đúng luật của bộ nạp ca (7 trường, trường input theo từng loại, `answerable` khớp nhãn, id không trùng).
Sai một điểm thì cả bộ đánh giá không nạp được.

## Cấu trúc

| Đường dẫn | Vai trò |
|---|---|
| `SKILL.md` | frontmatter (`name`, `description`, `metadata`) và quy trình 6 bước |
| `scripts/check_case.py` | kiểm bản nháp, chỉ đọc |
| `scripts/add_case.py` | kiểm lại rồi thêm ca vào đúng một file |
| `scripts/case_rules.py` | luật dùng chung, chuyển từ bộ nạp ca của Mock Project |
| `references/*.md` | định dạng từng loại ca, chỉ đọc khi cần |
| `assets/draft.json` | mẫu bản nháp |

`name` là `add-eval-case`, trùng tên thư mục. `description` nêu skill làm gì, dùng khi nào và không dùng khi nào.

## Kiểm tra

```powershell
python -m pytest test_s01.py
```

## Còn thiếu

Ảnh chụp một lần agent thật gọi đúng skill. Sẽ bổ sung vào thư mục này.

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
