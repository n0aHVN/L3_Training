# A01 · Vòng lặp agent

Tình huống nhỏ "CI đang đỏ" (case study của A01 trong roadmap): agent đọc log, mở file lỗi, sửa và nói nguyên nhân. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Vòng lặp: giới hạn, chống lặp, tối đa 3 vòng sửa, chuyển cho người | [agent.py](agent.py) |
| Chạy thật qua OpenRouter | [run.py](run.py), [runs/](runs/) |
| Việc phải chuyển cho người | [runs/escalations.jsonl](runs/escalations.jsonl) |
| Test từng stop reason và từng lối thoát, không gọi model | [test_a01.py](test_a01.py) |

## Mức tự chủ và vì sao dùng agent

- **Mức L2 (tool agent)** trên thang L0 (hỗ trợ) đến L4 (chạy nền): model chọn tool trong một vòng lặp ngắn; hệ thống chỉ cho ghi một file trong bộ nhớ, không có hành động ra ngoài.
- **Vì sao không dùng workflow cố định:** file cần mở phụ thuộc nội dung log, và sửa đúng hay chưa chỉ biết sau khi chạy test. Kết quả kiểm được bằng code nên agent có điểm dừng rõ.
- **Nói thật:** tình huống demo chỉ có một file nguồn, nên một chuỗi cố định (đọc log, đọc file, sửa) cũng làm được. Agent đáng dùng khi chưa biết trước file lỗi.

## Kết quả chạy thật

| Log | Giới hạn đặt | Trạng thái dừng | Ghi chú |
|---|---|---|---|
| [normal](runs/normal.jsonl) | mặc định | `verified_done` | 5 lượt, 2616 token, test qua |
| [gate_retry](runs/gate_retry.jsonl) | mặc định | `verified_done` | 6 lượt, 3363 token, cổng kiểm tra trượt một lần |
| [turn_limit](runs/turn_limit.jsonl) | 1 lượt | `max_turns_reached` | |
| [token_limit](runs/token_limit.jsonl) | 100 token | `token_budget_exhausted` | Đã dùng 390: vượt một lượt gọi |
| [time_limit](runs/time_limit.jsonl) | 0,2 giây | `deadline_exceeded` | |
| [max_tokens](runs/max_tokens.jsonl) | output 5 token | `output_truncated` | Không coi là thành công |
| [no_progress](runs/no_progress.jsonl) | yêu cầu đọc đi đọc lại một file | `no_progress_needs_human` | Lần gọi giống hệt thứ 3 không được chạy |
| [fix_rounds](runs/fix_rounds.jsonl) | cổng kiểm tra giả lập không bao giờ đạt | `check_failed_needs_human` | Gửi lại 3 lần rồi dừng |

`no_progress` và `fix_rounds` là hai tình huống được dựng ra để ép đúng lối thoát đó. `gate_retry` cũng cố ý chỉ hỏi nguyên nhân để cổng kiểm tra phải trượt một lần: lượt 4 model báo xong khi chưa sửa, `check` trượt (`assert 3 == 6`), lượt 5 `write_file`, lượt 6 `check` đạt.

`tool_use`, `end_turn`, `max_tokens` có trong log thật. `pause_turn`, `refusal`, `stop_sequence` và stop reason lạ chỉ được kiểm bằng test giả lập.

## Đối chiếu DoD (module Agent)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| Vòng lặp có giới hạn, xử lý mọi stop reason (A01) | Đạt | `agent.py`, `test_a01.py`, 8 log |
| AG 01: nêu mức tự chủ và vì sao dùng agent | Đạt | mục "Mức tự chủ" ở trên |
| AG 02: nhiều lối thoát trong code | Đạt | xong tự nhiên, số lượt, token, thời gian, không tiến triển, chuyển cho người |
| AG 07: kiểm bằng code trước, tối đa 3 vòng sửa, phản hồi cụ thể | Đạt | `check()` là test thật, không có LLM chấm; log `fix_rounds` |

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>ci.log: test_total fail, assert 3 == 6<br/>total.py bị lỗi<br/>2 tool: read_file, write_file"] --> R0

    subgraph RUNS["VÒNG LẶP NGOÀI: run.py, 8 kịch bản"]
        R0["Lấy kịch bản tiếp theo và giới hạn của nó<br/>chép lại file gốc, chọn đề bài"]
    end

    R0 --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["Gửi messages và tools cho model"]
        C --> E{"Gọi API thành công?"}
        E -->|"có: cộng lượt và token"| R{"stop_reason?"}
        R -->|"tool_use"| SAME{"Cùng tool, cùng tham số<br/>lần thứ 3?"}
        R -->|"pause_turn"| P["Nối reply vào messages"]
        R -->|"end_turn"| V{"check(): test_total đạt chưa?"}
        K["Thêm kết quả tool vào messages"]
        ROUND{"Đã gửi lại 3 vòng?"}
        F["Thêm lời nhắn Chưa đạt kèm lỗi vào messages"]
        V -->|"chưa đạt"| ROUND
        ROUND -->|"chưa"| F
    end

    SAME -->|"chưa"| N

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
    SAME -->|"đúng"| H1["Dừng: no_progress_needs_human"]
    ROUND -->|"rồi"| H2["Dừng: check_failed_needs_human"]
    V -->|"đạt"| OK["Dừng: verified_done"]

    H1 --> ASK["escalate(): ghi cho người xem<br/>(cả refused_needs_human)"]
    H2 --> ASK
    X3 -->|"nếu là refusal"| ASK
    ASK --> ESC[("runs/escalations.jsonl")]

    X1 --> LOG[("runs/tên-kịch-bản.jsonl")]
    X2 --> LOG
    X3 --> LOG
    H1 --> LOG
    H2 --> LOG
    OK --> LOG
    LOG -->|"LẶP LẠI (ngoài): kịch bản tiếp theo"| R0

    FILES[("ci.log, total.py<br/>(trong bộ nhớ)")] -.->|"đọc"| Q
    W ==>|"FILE ĐƯỢC SỬA Ở ĐÂY"| FILES
    FILES -.->|"chạy lại test"| V

    style W fill:#ffe0b2,stroke:#e65100,color:#000
    style FILES fill:#ffe0b2,stroke:#e65100,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style F fill:#ffcdd2,stroke:#d32f2f,color:#000
    style H1 fill:#e1bee7,stroke:#7b1fa2,color:#000
    style H2 fill:#e1bee7,stroke:#7b1fa2,color:#000
    style ASK fill:#e1bee7,stroke:#7b1fa2,color:#000
    style OK fill:#c8e6c9,stroke:#2e7d32,color:#000
    linkStyle 18,19,20 stroke:#d32f2f,stroke-width:3px
    linkStyle 37 stroke:#7b1fa2,stroke-width:3px
```

Mũi tên đỏ là vòng lặp của agent, mũi tên tím là vòng lặp kịch bản, ô tím là chỗ cần người, cam là chỗ code bị sửa. Sơ đồ lược bớt việc ghi từng sự kiện vào log. Thứ tự gọi tool do model chọn, code không ép.

## Chạy lại

```powershell
python -m pytest -q
python run.py   # cần OPENROUTER_API_KEY và OPENROUTER_MODEL trong biến môi trường
```

## Giới hạn

- Ngân sách token được kiểm trước mỗi lượt nên có thể vượt đúng một lượt.
- Chống lặp chỉ so tool và tham số giống hệt; đọc lại một file sau khi sửa cũng được tính vào 3 lần.
- "Chuyển cho người" là một dòng ghi ra file, chưa gửi thông báo cho ai.
- Cổng kiểm tra chỉ chạy đúng một test của tình huống này.
- Chưa retry lỗi API.

Có AI (Claude Code) hỗ trợ.
