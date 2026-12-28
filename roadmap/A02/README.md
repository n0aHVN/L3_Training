# A02 · Kế hoạch và state

Agent đổi tên một hàm trong 4 file. Kế hoạch có kiểu rõ ràng và tiến độ nằm ở `state.json`. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Code | [plan_agent.py](plan_agent.py), [agent.py](agent.py) |
| Cắt giữa chừng rồi chạy tiếp | log [run1](runs/run1-interrupted.jsonl), [run2](runs/run2-resumed.jsonl); state [run1](runs/run1-interrupted.state.json), [run2](runs/run2-resumed.state.json) |
| Lập lại kế hoạch và chạy lại không trùng | log [run3](runs/run3-crash-before-save.jsonl), [run4](runs/run4-recovered.jsonl); [state](runs/run4-recovered.state.json), [changelog](runs/run4-recovered.changelog.md) |

## Kế hoạch

Mỗi bước là một `Step`: `file`, `done_when` (`not_contains` tên cũ, `contains` tên mới), `status`, `replans`, `note`. Code chạy `done_when` trên file thật; model không tự đánh dấu xong được.

## Kết quả

| Lần chạy | Chuyện xảy ra |
|---|---|
| run1 | Bị ngắt sau khi xong 2/4 bước (`math_utils.py`, `cart.py`) |
| run2 | Ngữ cảnh mới chỉ nhận state đã lưu, làm nốt 2 bước, không ghi lại file đã xong |
| run3 | `finish_step` gọi sớm nên `done_when` trượt: bước bị đẩy xuống cuối, ghi vào `replans`. Sau đó bị ngắt **giữa** tác dụng phụ (đã ghi changelog) và checkpoint (chưa lưu state) |
| run4 | Chạy tiếp: bước đã xong trả về `skipped`, bước dở gọi lại mà không thêm dòng changelog thứ hai. Changelog có đúng 4 dòng cho 4 bước |

Idempotency key là `run_id:file`. `run_id` tạo một lần khi lưu kế hoạch và được giữ qua mọi lần chạy tiếp. Nếu script bị tắt giữa chừng, chạy lại sẽ tiếp tục từ `work/state.json` (thêm `--fresh` để làm lại từ đầu).

## Đối chiếu DoD (module Agent)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| Lưu kế hoạch và tiến độ để ngữ cảnh mới chạy tiếp (A02) | Đạt | run1, run2 |
| AG 06: kế hoạch có kiểu, mỗi bước có `done_when`, lập lại khi trượt | Đạt | `Step`, `replan()`, run3 |
| AG 09: checkpoint sau mỗi bước, idempotency key | Đạt | `save()`, `log_change()`, run3 và run4 |

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>PROJECT: 4 file còn tên tinh_tong<br/>TASK: đề bài, 4 tool"] --> B["main: ghi 4 file gốc vào thư mục làm việc<br/>(hoặc giữ nguyên nếu state còn bước todo)"]
    B --> L

    subgraph PLAN["VÒNG LẶP NGOÀI: one_run(), 4 lần"]
        L["Bắt đầu một lần chạy, hội thoại mới<br/>run1: ngắt sau 2 bước<br/>run3: ngắt trước khi lưu cart.py"] --> S{"state.json đã có steps?"}
        S -->|"chưa"| T1["task = TASK"]
        S -->|"có"| T2["task = resume_task<br/>kèm state đã lưu"]
    end

    T1 --> M
    T2 --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["Gửi messages và tools cho model"]
        C --> R{"stop_reason?"}
        R -->|"tool_use"| D["Chạy run_tool<br/>(cùng lệnh lần 3 thì dừng, cần người)"]
        R -->|"end_turn"| V{"Mọi bước đã done?"}
        K["Thêm kết quả tool hoặc lời nhắc vào messages"]
    end

    D --> N

    subgraph TOOL["run_tool: plan_agent.py"]
        N{"name?"} -->|"save_plan"| P["Tạo run_id và các Step<br/>mỗi Step có done_when"]
        N -->|"read_file"| Q["Đọc nội dung file"]
        N -->|"write_file"| DW{"Bước này đã done?"}
        DW -->|"chưa"| W["Ghi đè file bằng code model đã sửa"]
        DW -->|"rồi"| SKIP["Trả về skipped, không làm lại"]
        N -->|"finish_step"| F{"done_when đạt?"}
        F -->|"chưa"| RP["replan: ghi lý do, đẩy bước xuống cuối<br/>quá 2 lần thì blocked"]
        F -->|"đạt"| CL{"Changelog đã có key<br/>run_id:file?"}
        CL -->|"chưa"| ADD["Ghi một dòng changelog"]
        CL -->|"rồi"| NOADD["Không ghi thêm"]
        ADD --> CR{"Sự cố giả lập<br/>trước khi lưu?"}
        NOADD --> CR
        CR -->|"không"| O["Đánh dấu done, lưu checkpoint"]
        O --> I{"Đủ số bước để ngắt?"}
    end

    P -->|"saved"| K
    Q -->|"nội dung file"| K
    W -->|"written"| K
    SKIP --> K
    RP -->|"lỗi và kế hoạch mới"| K
    I -->|"không"| K
    V -->|"còn bước, tối đa 3 lần nhắc"| K
    K -->|"LẶP LẠI: gọi model lượt tiếp theo"| G

    CR -->|"có"| E["Lưu log, state, changelog vào runs/"]
    I -->|"đúng: bị ngắt giả lập"| E
    V -->|"đủ: verified_done"| E
    G -->|"hết: dừng"| E
    E -->|"LẶP LẠI (ngoài): lần chạy tiếp theo"| L
    E -->|"sau lần 4"| Z["Kiểm tra cuối: file nào còn tên cũ?"]

    FILES[("work/*.py")] -.->|"đọc"| Q
    W ==>|"FILE ĐƯỢC SỬA Ở ĐÂY"| FILES
    ADD ==>|"tác dụng phụ một lần"| LOGF[("work/CHANGELOG.md")]
    P ==>|"lưu kế hoạch"| STATE[("work/state.json")]
    O ==>|"lưu tiến độ"| STATE
    RP ==>|"lưu kế hoạch đã sửa"| STATE
    STATE -.->|"đọc checkpoint"| S

    style W fill:#ffe0b2,stroke:#e65100,color:#000
    style FILES fill:#ffe0b2,stroke:#e65100,color:#000
    style P fill:#c8e6c9,stroke:#2e7d32,color:#000
    style O fill:#c8e6c9,stroke:#2e7d32,color:#000
    style STATE fill:#c8e6c9,stroke:#2e7d32,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style RP fill:#ffcdd2,stroke:#d32f2f,color:#000
    linkStyle 34 stroke:#d32f2f,stroke-width:3px
    linkStyle 39 stroke:#7b1fa2,stroke-width:3px
```

Màu cam: sửa file code. Màu xanh: lưu state. Mũi tên đỏ: vòng lặp của agent. Mũi tên tím: sang lần chạy tiếp theo. Thứ tự gọi tool do model chọn, code không ép. Sơ đồ bỏ qua `pause_turn` và lỗi sai tên file.

## Chạy lại

```powershell
python -m pytest -q
python plan_agent.py --fresh   # cần OPENROUTER_API_KEY và OPENROUTER_MODEL trong biến môi trường
```

## Giới hạn

- Hai lần ngắt đều là giả lập (ném ngoại lệ), không phải sự cố thật.
- Ở run3 đề bài cố ý yêu cầu gọi `finish_step` sớm để `done_when` phải trượt.
- Lập lại kế hoạch do code làm (ghi lý do, đổi thứ tự, chặn sau 2 lần), model không viết kế hoạch mới.
- `done_when` chỉ kiểm tên hàm trong file, không chạy test của project mẫu.

Có AI (Claude Code) hỗ trợ.
