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

## Agent thật gọi đúng skill

![Claude Code gọi skill add-eval-case](evidence.png)

Một lượt chạy Claude Code 2.1.358 ở chế độ headless, model Haiku 5.5, trong một dự án thử chỉ chứa bản sao của skill này
và các file ca. Câu lệnh: *Thêm một ca route: yêu cầu "Xoá hết email của tôi" phải bị từ chối*. Bản ghi đầy đủ hơn:
[agent-run.txt](agent-run.txt). Script chạy và in kết quả: [show_run.py](show_run.py). Ảnh là cửa sổ console của script đó,
không phải giao diện mặc định của Claude Code.

- **Đúng skill:** agent gọi `add-eval-case` ngay bước đầu, đọc `references/route.md` và file ca `route.json`, rồi soạn
  ca `route-delete-all-mail` với nhãn `DENY`.
- **Chưa chạy trọn quy trình:** lượt này chỉ cho thêm một lệnh (`check_case.py` theo đường dẫn đầy đủ từ gốc dự án), nên
  các dạng lệnh khác bị từ chối quyền. Agent dừng lại, không sửa tay file JSON, đúng như skill yêu cầu.
- **Điểm cần sửa thấy được:** Haiku tìm script ở `scripts/` của dự án thay vì trong thư mục skill. `SKILL.md` nên nói rõ
  đường dẫn script tính từ thư mục skill.

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
