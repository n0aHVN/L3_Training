# Mục 5 · Trả tool_result đúng hợp đồng (AG 03)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [host.py](host.py), [runs/parallel.json](runs/parallel.json) (lượt chạy thật), [live_parallel.py](live_parallel.py), [test_05_results.py](test_05_results.py)

| Yêu cầu | Trong `host.py` |
|---|---|
| Mọi `tool_result` nằm trong message kế tiếp | Một message `user` ngay sau message `assistant` |
| Đúng id | `tool_use_id` lấy từ từng khối `tool_use` |
| Gộp hết kết quả song song | Chạy bằng `asyncio.gather`, trả chung một message |
| Lỗi là `is_error` kèm thông báo làm được | Lỗi của tool, bị từ chối, gọi lặp, dịch vụ không chạy |
| Giữ nguyên nội dung của model | `content` của assistant gửi lại y nguyên, gồm cả thinking |

## Lượt chạy thật

`anthropic/claude-sonnet-5.5` qua endpoint Messages của OpenRouter; tool chạy trên MCP server qua stdio. Đề bài: tra BUG-101, BUG-104 và BUG-999 cùng lúc.

| Bước | Nội dung |
|---|---|
| `assistant` | 3 khối `tool_use` `issue_get` |
| `user` | 3 khối `tool_result` cùng thứ tự id; riêng BUG-999 có `is_error: true` và "Call issue_search to find the right id." |
| `assistant` | Bảng trạng thái, nói rõ BUG-999 không tồn tại và đề nghị tìm |

Chi phí 0,0087 USD.

**Kiểm chứng:** test với model giả còn kiểm tra: lỗi tạm thời được thử lại tối đa 3 lần rồi báo `is_error`; gọi y hệt lần thứ 3 bị chặn; lượt cuối dùng `tool_choice: none`.

**Giới hạn:** đi qua OpenRouter, không gọi thẳng API của Anthropic. Mỗi lượt có thể do nhà cung cấp khác nhau phục vụ (ghi trong `responses`).

`python live_parallel.py` chỉ gọi model khi chưa có file trong `runs/`. Gọi model cần `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` (không commit).

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python live_parallel.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
