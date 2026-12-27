# T02 · MCP architecture

MCP server nhỏ cho Mock Project (thư và lịch, dữ liệu giả), viết bằng SDK chính thức `mcp` 2.4.1, chạy qua stdio.

## Bằng chứng theo đề

| Đề yêu cầu | Ở đâu |
|---|---|
| MCP server | [server.py](server.py), cấu hình [.mcp.json](.mcp.json) |
| Client gọi được server | [client.py](client.py) → [runs/client_output.txt](runs/client_output.txt), ảnh chụp ở dưới |
| Thông điệp JSON-RPC thô | [runs/stdio_jsonrpc.jsonl](runs/stdio_jsonrpc.jsonl) |
| Vì sao chọn stdio | Mục dưới |

![Client gọi MCP server qua stdio: liệt kê tools, resources, prompts và gọi tool, có một lần lỗi](evidence.png)

## Host, client, server

| Vai | Là gì | Trong bài |
|---|---|---|
| Host | Ứng dụng chứa model, quyết định có gọi tool hay không | Ứng dụng đọc `.mcp.json` rồi khởi động server |
| Client | Thành phần trong host, mỗi client giữ một kết nối tới một server | `Client` của SDK, hoặc client gõ tay JSON-RPC trong `client.py` |
| Server | Cung cấp khả năng qua giao thức chung, tự kiểm tra đầu vào | `server.py` |

## Tools, resources, prompts

| Primitive | Ai quyết định dùng | Trong bài |
|---|---|---|
| Tool | Model | `search_emails`, `get_email`, `list_events` |
| Resource | Ứng dụng (host) | `mock://mailbox/guide`: hướng dẫn đọc hộp thư |
| Prompt | Người dùng | `day_brief`: tóm tắt một ngày |

Phía client còn có sampling, roots, elicitation; bài này không dùng.

## Vì sao chọn stdio

| | stdio | Streamable HTTP |
|---|---|---|
| Nơi chạy | Cùng máy, là tiến trình con của host | Máy chủ từ xa |
| Số client | Một | Nhiều |
| Xác thực | Không qua mạng; khoá lấy từ biến môi trường | Token ở mỗi request, nên dùng OAuth 2.1 |
| Vận hành | Không mở cổng, không cần triển khai | Cần TLS, xác thực, giám sát |

Chọn **stdio** vì server phục vụ một người trên một máy, không cần mở cổng. Sẽ chuyển sang **Streamable HTTP** khi nhiều người hoặc nhiều host cần dùng chung một server, hoặc khi server phải giữ khoá mà máy người dùng không được có.

## Thương lượng khả năng

Trace thô gửi `initialize` với phiên bản `2025-11-25`; server trả về khả năng `tools`, `resources`, `prompts`. Client của SDK thì thỏa thuận `2026-07-28`.

**Ngoài roadmap:** theo [Key Changes của bản 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog), bản này bỏ bắt tay `initialize` (mỗi request tự mang phiên bản và khả năng) và đánh dấu sắp bỏ roots, sampling, logging. Roadmap vẫn ghi "capability negotiation at initialisation" và liệt kê sampling, roots.

## Chạy lại

```powershell
pip install -r requirements.txt
```

```powershell
python client.py
```

```powershell
python -m pytest -q
```

## Giới hạn

- Chưa nối vào host thương mại như Claude Desktop. Client trong bài là client của SDK và client gõ tay.
- Chưa dựng bản Streamable HTTP; phần so sánh ở trên là giải thích.
