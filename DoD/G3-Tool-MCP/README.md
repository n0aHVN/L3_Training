# G3 · Tool Calling, MCP

Một MCP server cho bug tracker và bằng chứng cho 7 mục DoD. Mỗi thư mục là một bài nộp độc lập, nên mã dùng chung được sao chép vào từng thư mục.

| Mục | Thư mục | Tự đánh giá |
|---|---|---|
| 1 | [01-tool-schemas](01-tool-schemas) | Đạt |
| 2 | [02-mcp-server](02-mcp-server) | Đạt |
| 3 | [03-threat-model-denied-call](03-threat-model-denied-call) | Đạt |
| 4 | [04-tool-selection-eval](04-tool-selection-eval) | Đạt (holdout: Haiku 5.5 100%, qua ngưỡng 90%; Solar Mini 80–85%, chưa qua) |
| 5 | [05-tool-results](05-tool-results) | Đạt |
| 6 | [06-agent-tool-design](06-agent-tool-design) | Đạt |
| 7 | [07-tool-choice-strict](07-tool-choice-strict) | Đạt |

`python run_tests.py` kiểm tra các bản sao giống nhau rồi chạy test của từng thư mục.
