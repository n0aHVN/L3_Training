# Mục 1 · Thiết kế schema cho tool (T01)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [tools.py](tools.py) (định nghĩa), [service.py](service.py) (kiểm tra và thực thi), [runs/errors.json](runs/errors.json) (lỗi model nhận được), [test_01_schemas.py](test_01_schemas.py)

Sáu tool cho một bug tracker. Mỗi tool một ý định của người dùng.

| Tool | Việc | Scope | Input bắt buộc |
|---|---|---|---|
| `issue_search` | Tìm, phân trang | `issues:read` | không |
| `issue_get` | Đọc một issue | `issues:read` | `id` |
| `issue_create` | Tạo bug | `issues:write` | title, description, severity, component, `idempotency_key` |
| `issue_comment` | Thêm comment | `issues:write` | `id`, body, `idempotency_key` |
| `issue_set_status` | Đổi trạng thái | `issues:write` | `id`, status, `idempotency_key` |
| `issue_delete` | Xoá hẳn | `issues:delete` | `id`, `idempotency_key` |

- **Tên** theo dạng `issue_<việc>`. **Mô tả** nói làm gì, khi nào dùng và không làm gì.
- **Input có kiểu:** enum cho severity và status, pattern cho `id`, component và idempotency key, giới hạn 1–20 cho `limit`, `additionalProperties: false`.
- **Lỗi làm theo được:** nêu trường, giá trị sai, giá trị cho phép và việc cần làm tiếp. Ví dụ: `BUG-999 does not exist. Call issue_search to find the right id.`

**Kiểm chứng:** test duyệt từng tool (tên, mô tả, kiểu và mô tả của mọi trường) và 8 lỗi điển hình.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python demo_errors.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
