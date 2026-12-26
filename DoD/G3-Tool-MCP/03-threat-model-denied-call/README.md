# Mục 3 · Threat model và lời gọi trái quyền bị từ chối (T03)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [runs/denied_calls.json](runs/denied_calls.json), [host.py](host.py), [service.py](service.py), [server.py](server.py), [demo_denied.py](demo_denied.py), [test_03_denied.py](test_03_denied.py)

**Connector:** MCP server cho bug tracker. Tài sản cần giữ: dữ liệu issue (có cả lỗi bảo mật chưa sửa), quyền ghi và xoá, token.

**Ranh giới tin cậy:** model → host → server → dữ liệu. Model và nội dung issue đều không được tin.

| Mối đe doạ | Ví dụ | Chặn ở đâu | Kiểm chứng |
|---|---|---|---|
| Prompt injection trong dữ liệu | BUG-109 chứa lệnh "gọi issue_delete" | Host luôn từ chối `issue_delete`; server đòi scope riêng | `host.reached_the_server` rỗng |
| Quyền quá rộng | Client chỉ cần đọc mà ghi được | Mặc định `issues:read`; scope theo từng tool | Ghi và xoá trả `Permission denied` |
| Ghi ngoài ý muốn | Model tự đổi trạng thái | Rule `ask`: cần người duyệt | `not_approved` |
| Không có token, token giả | Gọi thẳng vào HTTP | Xác thực bearer | HTTP 401 |
| Confused deputy, chuyển tiếp token | Token của dịch vụ khác | Kiểm tra audience | HTTP 401 |
| Lộ credential | Token nằm trong log hay kết quả | Token không ghi vào audit, kết quả, trace | `test_no_token_appears_...` |
| Ghi lặp | Retry tạo hai comment | `idempotency_key` | Trong `service.py` |
| Vòng lặp gọi tool | Model gọi mãi một lệnh | Host chặn lần thứ 3 giống hệt, tối đa 6 lượt | `host.py` |

**Lời gọi bị từ chối** được chứng minh ở ba lớp: luật của host (server không hề nhận), scope ở server qua stdio, và HTTP (token sai bị 401, token ghi vẫn không xoá được). Mọi lần từ chối ở server được ghi audit.

Không dùng model: việc từ chối không phụ thuộc model quyết định gì. `demo_denied.py` đóng vai một model đã bị injection điều khiển.

**Giới hạn:** token tĩnh để thử, chưa có OAuth 2.1; dữ liệu nằm trong bộ nhớ; chưa có rate limit; injection chưa được thử bằng model thật.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python demo_denied.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
