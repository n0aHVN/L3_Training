# A07 · Subagents

Agent chính giao log của mỗi dịch vụ cho một subagent `log-investigator` riêng. Model: Claude Haiku 5.5 qua OpenRouter. Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Mô tả subagent | [agents/log-investigator.md](agents/log-investigator.md) |
| Code giao việc | [delegate.py](delegate.py) |
| Log giao việc và kết quả trả về | [delegation.jsonl](runs/delegation.jsonl) |

## Kết quả

- Subagent hẹp: một dịch vụ, một tool (`read_log`), trả đúng 3 dòng `Root cause / Evidence / Confidence`.
- Hai việc độc lập chạy song song; payment 2725 token, mail 2660 token.
- Agent chính kiểm định dạng và dòng bằng chứng có thật trong log trước khi dùng: cả hai đạt.

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>log payment và log mail<br/>TASK cho agent chính<br/>agents/log-investigator.md"] --> M

    subgraph MAIN["VÒNG LẶP CHÍNH: agent.py, tối đa 4 lượt"]
        M["messages = [task]"] --> C["Gọi model, tool duy nhất: delegate"]
        C --> R{"stop_reason?"}
        R -->|"tool_use"| CH
        K["Thêm kết quả delegate vào messages"]
    end

    subgraph DEL["run_tool: delegate.py"]
        CH{"Đúng tool và đúng dịch vụ?"}
        CH -->|"sai"| ERR["ValueError trả về cho agent chính"]
        CH -->|"đúng"| POOL["Chạy song song, mỗi dịch vụ một subagent<br/>bản mô tả việc là tin nhắn đầu tiên"]
    end

    POOL --> M2

    subgraph SUB["VÒNG LẶP CỦA SUBAGENT: agent.py, tối đa 3 lượt, ngữ cảnh riêng"]
        M2["messages = [brief]"] --> C2["Gọi model, tool duy nhất: read_log"]
        C2 --> R2{"stop_reason?"}
        R2 -->|"tool_use"| RL["Trả về log của đúng dịch vụ này"]
        RL -->|"LẶP LẠI: subagent đọc kết quả"| C2
        R2 -->|"end_turn"| SUM["Tóm tắt 3 dòng:<br/>Root cause, Evidence, Confidence"]
    end

    SUM --> V{"verify(): đúng 3 dòng và<br/>dòng bằng chứng có trong log?"}
    V -->|"gắn nhãn verified hoặc lỗi"| BACK["Trả JSON: service, status,<br/>summary, check, số token"]
    BACK --> K
    ERR --> K
    K -->|"LẶP LẠI: agent chính đọc kết quả"| C

    R -->|"end_turn hoặc lý do khác"| X["Câu trả lời tối đa 3 dòng"]
    X ==>|"lưu mọi sự kiện"| LOG[("runs/delegation.jsonl")]

    LOGS[("log từng dịch vụ<br/>(trong bộ nhớ)")] -.->|"đọc"| RL

    style POOL fill:#bbdefb,stroke:#1565c0,color:#000
    style SUM fill:#c8e6c9,stroke:#2e7d32,color:#000
    style V fill:#ffe0b2,stroke:#e65100,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    linkStyle 10,16 stroke:#d32f2f,stroke-width:3px
```

Mũi tên đỏ là vòng lặp, xanh dương là chỗ giao việc song song, cam là bước kiểm tra. verify() chỉ gắn nhãn, không chặn bản tóm tắt sai. Agent chính không nhìn thấy log. Sơ đồ lược bớt phần kiểm tra giới hạn ở đầu mỗi lượt và các stop reason khác của subagent.

## Chạy lại

```powershell
python -m pytest -q
python delegate.py   # cần OPENROUTER_API_KEY trong biến môi trường
```

## Giới hạn

- Phép kiểm chỉ chứng minh dòng bằng chứng có thật, không chứng minh kết luận đúng.
- Dùng trong Claude Code thì chép file vào `.claude/agents/` và đổi tên tool cho phù hợp.

Có AI (Claude Code) hỗ trợ.
