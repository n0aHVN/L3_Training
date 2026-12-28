# A01 · Vòng lặp agent

Tình huống nhỏ "CI đang đỏ" (case study của A01 trong roadmap): agent đọc log, mở file lỗi, sửa và nói nguyên nhân. Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Vòng lặp có giới hạn lượt, token, thời gian | [agent.py](agent.py) |
| Chạy thật (Claude Haiku 5.5 qua OpenRouter) | [run.py](run.py), [runs/](runs/) |
| Test từng stop reason và cổng kiểm tra, không gọi model | [test_a01.py](test_a01.py) |

## Bốn bước của vòng lặp trong `agent.py`

| Bước | Ở đâu |
|---|---|
| Gọi tool | `output, failed = run_tool(...)` |
| Quan sát | Kết quả được nối vào `messages` thành `tool_result` (chú thích `OBSERVE`), lượt gọi sau model đọc nó |
| Đánh giá | Model đọc kết quả rồi chọn gọi tool tiếp hay báo xong. Khi báo xong, `check()` (chú thích `EVALUATE`) chạy lại test; chưa đạt thì lỗi được gửi lại và lặp tiếp |
| Dừng | `verified_done`, một giới hạn (đầu vòng `while`), hoặc một stop reason khác |

Log [gate_retry](runs/gate_retry.jsonl) cho thấy đủ vòng: lượt 4 model báo xong khi chưa sửa → `check` trượt (`assert 3 == 6`) → lượt 5 `write_file` → lượt 6 `check` đạt → `verified_done`. Ở lượt chạy này đề bài cố ý chỉ hỏi nguyên nhân, để cổng kiểm tra phải trượt một lần.

## Kết quả chạy thật

| Log | Giới hạn đặt | Trạng thái dừng | Ghi chú |
|---|---|---|---|
| [normal](runs/normal.jsonl) | mặc định | `verified_done` | 5 lượt, 4509 token, test qua |
| [gate_retry](runs/gate_retry.jsonl) | mặc định | `verified_done` | 6 lượt, 7080 token, cổng kiểm tra trượt một lần |
| [turn_limit](runs/turn_limit.jsonl) | 1 lượt | `max_turns_reached` | |
| [token_limit](runs/token_limit.jsonl) | 100 token | `token_budget_exhausted` | Đã dùng 639: vượt một lượt gọi |
| [time_limit](runs/time_limit.jsonl) | 1,5 giây | `deadline_exceeded` | |
| [max_tokens](runs/max_tokens.jsonl) | output 5 token | `output_truncated` | Không coi là thành công |

`tool_use`, `end_turn`, `max_tokens` có trong log thật. `pause_turn`, `refusal`, `stop_sequence` và stop reason lạ chỉ được kiểm bằng test giả lập.

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>ci.log: test_total fail, assert 3 == 6<br/>total.py bị lỗi<br/>2 tool: read_file, write_file"] --> R0

    subgraph RUNS["VÒNG LẶP NGOÀI: run.py, 6 kịch bản"]
        R0["Lấy kịch bản tiếp theo và giới hạn của nó<br/>chép lại file gốc, chọn đề bài"]
    end

    R0 --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["Gửi messages và tools cho model"]
        C --> E{"Gọi API thành công?"}
        E -->|"có: cộng lượt và token"| R{"stop_reason?"}
        R -->|"tool_use"| N
        R -->|"pause_turn"| P["Nối reply vào messages"]
        R -->|"end_turn"| V{"check(): test_total đạt chưa?"}
        K["Thêm kết quả tool vào messages"]
        F["Thêm lời nhắn Chưa đạt kèm lỗi vào messages"]
        V -->|"chưa đạt"| F
    end

    subgraph TOOL["run_tool: run.py"]
        N{"tool và file nào?"}
        N -->|"read_file, file có thật"| Q["Trả về nội dung file"]
        N -->|"write_file vào total.py"| W["Ghi total.py, trả về written"]
        N -->|"file lạ hoặc ghi file khác"| ERR["Trả lỗi về cho model"]
    end

    Q --> K
    W --> K
    ERR --> K
    K -->|"LẶP LẠI: gọi model lượt tiếp theo"| G
    F -->|"LẶP LẠI: sửa tiếp"| G
    P -->|"LẶP LẠI: gọi tiếp"| G

    G -->|"hết"| X1["Dừng: max_turns_reached,<br/>token_budget_exhausted<br/>hoặc deadline_exceeded"]
    E -->|"lỗi"| X2["Dừng: api_error<br/>hoặc deadline_exceeded"]
    R -->|"lý do khác"| X3["Dừng: output_truncated,<br/>refused_needs_human,<br/>stop_sequence_hit<br/>hoặc unhandled_stop_reason"]
    V -->|"đạt"| OK["Dừng: verified_done"]

    X1 --> LOG[("runs/tên-kịch-bản.jsonl")]
    X2 --> LOG
    X3 --> LOG
    OK --> LOG
    LOG -->|"LẶP LẠI (ngoài): kịch bản tiếp theo"| R0

    FILES[("ci.log, total.py<br/>(trong bộ nhớ)")] -.->|"đọc"| Q
    W ==>|"FILE ĐƯỢC SỬA Ở ĐÂY"| FILES
    FILES -.->|"chạy lại test"| V

    style W fill:#ffe0b2,stroke:#e65100,color:#000
    style FILES fill:#ffe0b2,stroke:#e65100,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style F fill:#ffcdd2,stroke:#d32f2f,color:#000
    style OK fill:#c8e6c9,stroke:#2e7d32,color:#000
    linkStyle 16,17,18 stroke:#d32f2f,stroke-width:3px
    linkStyle 27 stroke:#7b1fa2,stroke-width:3px
```

Mũi tên đỏ là vòng lặp của agent, tím là vòng lặp kịch bản, cam là chỗ code bị sửa. Sơ đồ lược bớt việc ghi từng sự kiện vào log. Thứ tự gọi tool do model chọn, code không ép.

## Chạy lại

```powershell
python -m pytest -q
python run.py   # cần OPENROUTER_API_KEY trong biến môi trường
```

## Giới hạn

- Ngân sách token được kiểm trước mỗi lượt nên có thể vượt đúng một lượt (gate_retry dùng 7080 trên ngân sách 6000).
- Cổng kiểm tra chỉ chạy đúng một test của tình huống này.
- Chưa có chặn lặp (cùng tool, cùng tham số) và retry lỗi API.

Có AI (Claude Code) hỗ trợ.
