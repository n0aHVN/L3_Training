# Mục 7 · tool_choice auto hoặc none với strict tool use (PE 11, tài liệu Claude)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [live_strict.py](live_strict.py), request và response thật trong [runs/](runs), [tools.py](tools.py), [test_07_strict.py](test_07_strict.py)

[Tài liệu Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools): Sonnet 5.5, Sonnet 5.6, Opus 5.5, Opus 5.6, Fable 5.1 và 5.2 trả lỗi 400 khi ép `tool_choice` là `tool` hoặc `any`.

Model `anthropic/claude-sonnet-5.5` qua endpoint Messages của OpenRouter, ngày 26/12/2026.

| Request | `tool_choice` | Kết quả |
|---|---|---|
| [forced_tool](runs/forced_tool.json) | `tool` | 400: không hỗ trợ ở model này |
| [forced_any](runs/forced_any.json) | `any` | 400: không hỗ trợ ở model này |
| [strict_probe](runs/strict_probe.json) | `auto`, schema strict còn `minimum`/`maximum` | 400: `properties maximum, minimum are not supported`, nghĩa là `strict` thật sự đến được API của model |
| [auto_strict](runs/auto_strict.json) | `auto`, 5 tool `strict: true` | 200, gọi `issue_search` với tham số qua được schema |
| [none](runs/none.json) | `none` | 200, không gọi tool |

**Cách dùng trong host**
- Bình thường dùng `auto`; muốn model gọi tool thì viết trong prompt và kiểm tra có `tool_use`.
- Schema gửi ở chế độ strict bỏ `minimum` và `maximum`; server vẫn kiểm tra giới hạn đó.
- `none` chặn gọi tool nhưng **không bảo đảm có câu trả lời**: ở request `none`, model chỉ trả khối thinking. Host coi đó là không có câu trả lời.

Chi phí 0,0091 USD; 3 request bị từ chối không tính phí.

**Giới hạn:** đi qua OpenRouter; chưa thử trên Opus 5.5.

`python live_strict.py` chỉ gửi request chưa có file trong `runs/`. Gọi model cần `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` (không commit).

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python live_strict.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
