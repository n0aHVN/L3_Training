# Mục 2 · MCP server và kiến trúc (T02)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [server.py](server.py), [.mcp.json](.mcp.json) (cấu hình), [transports.py](transports.py), [runs/stdio_jsonrpc.jsonl](runs/stdio_jsonrpc.jsonl), [runs/http.json](runs/http.json), [test_02_mcp.py](test_02_mcp.py)

Server viết bằng SDK chính thức `mcp` 2.4.1.

## Host, client, server

| Vai | Là gì | Trong bài này |
|---|---|---|
| Host | Ứng dụng chứa model, giữ quyền và quyết định có gọi hay không | Ứng dụng đọc `.mcp.json` rồi khởi động server |
| Client | Thành phần trong host, mỗi client giữ một kết nối tới một server | `Client` của SDK, hoặc client gõ tay JSON-RPC trong `trace_mcp.py` |
| Server | Cung cấp khả năng qua giao thức chung, tự kiểm tra quyền | `server.py` |

Thông điệp là JSON-RPC 2.0.

## Transport

| Transport | Dùng khi | Quyền lấy từ đâu |
|---|---|---|
| stdio | Server chạy cục bộ, là tiến trình con của host | Biến môi trường `ISSUES_SCOPES` trong `.mcp.json`, mặc định chỉ đọc |
| Streamable HTTP | Server ở xa, nhiều client | Bearer token, được kiểm tra audience ở mỗi request |

## Primitive

| Phía | Primitive | Trong bài |
|---|---|---|
| Server | tools (model quyết định gọi) | 6 tool, chỉ liệt kê tool mà scope cho phép |
| Server | resources (dữ liệu để đọc) | `issues://conventions` |
| Server | prompts (mẫu do người dùng chọn) | `file_bug` |
| Client | sampling, roots, elicitation | Không dùng |

**Thỏa thuận khả năng:** trace stdio cho thấy `initialize` trả về `capabilities` gồm tools, resources và prompts.

## Chỗ roadmap đã khác bản giao thức mới (ngoài roadmap)

Client của SDK thỏa thuận phiên bản `2026-07-28` qua HTTP (xem `runs/http.json`). Theo [trang Key Changes của bản đó](https://modelcontextprotocol.io/specification/2026-07-28/changelog):

- Bỏ bắt tay `initialize`; mỗi request tự mang phiên bản và khả năng, server có thêm `server/discover`. Roadmap ghi "capability negotiation at initialisation".
- Roots, Sampling và Logging bị đánh dấu sắp bỏ. Roadmap liệt kê sampling và roots là client primitive.
- Elicitation chuyển sang kiểu request nhiều lượt.

Server này nhận cả hai kiểu: trace stdio dùng bắt tay `2025-11-25`.

**Giới hạn:** token là chuỗi ngẫu nhiên dùng để thử, không phải OAuth 2.1 đầy đủ (chưa có authorization server). Chưa nối vào một host thương mại như Claude Desktop.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python trace_mcp.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
