# A02 · Kế hoạch và state

Agent đổi tên một hàm trong 4 file; kế hoạch và tiến độ nằm ở `state.json`. Model: Claude Haiku 5.5 qua OpenRouter. Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Code | [plan_agent.py](plan_agent.py) |
| State lúc bị cắt / sau khi chạy tiếp | [run1](runs/run1-interrupted.state.json), [run2](runs/run2-resumed.state.json) |
| Log | [run1](runs/run1-interrupted.jsonl), [run2](runs/run2-resumed.jsonl) |

## Kết quả

- Lần 1 bị ngắt sau khi xong 2/4 file (`math_utils.py`, `cart.py`).
- Lần 2 có context mới, chỉ nhận mục tiêu và state đã lưu, làm nốt 2 file còn lại, không ghi lại file đã xong. Không còn file nào dùng tên cũ.
- Một bước chỉ được đánh dấu xong khi trong file không còn tên cũ.

## Toàn bộ luồng chạy

Màu cam: sửa file code. Màu xanh: lưu state. Mũi tên đỏ: vòng lặp của agent, lặp sau mỗi lần chạy tool. Mũi tên tím: sang lần chạy 2.

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>PROJECT: 4 file còn tên tinh_tong<br/>TASK: đề bài, TOOLS: 4 tool"] --> B["main: xoá work/, ghi lại 4 file gốc"]
    B --> L

    subgraph PLAN["VÒNG LẶP NGOÀI: plan_agent.py, chạy 2 lần"]
        L["Bắt đầu một lần chạy<br/>lần 1: stop_after = 2<br/>lần 2: stop_after = None"] --> S{"state.json đã có steps?"}
        S -->|"chưa, lần 1"| T1["task = TASK"]
        S -->|"có, lần 2"| T2["task = resume_task<br/>kèm state đã lưu"]
    end

    T1 --> M
    T2 --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["Gửi messages và tools cho model"]
        C --> R{"stop_reason?"}
        R -->|"tool_use"| D["Chạy run_tool với tool model chọn"]
        G -->|"hết"| X["Kết thúc, trả về status"]
        R -->|"end_turn: hết việc"| X
        K["Thêm kết quả tool vào messages"]
    end

    D --> N

    subgraph TOOL["run_tool: plan_agent.py"]
        N{"name?"} -->|"lượt đầu của lần 1: save_plan"| P["Tạo steps, tất cả todo"]
        N -->|"vòng 1 của mỗi file: read_file"| Q["Đọc nội dung file"]
        N -->|"vòng 2 của mỗi file: write_file"| W["Ghi đè file bằng code<br/>model đã sửa"]
        N -->|"vòng 3 của mỗi file: finish_step"| F{"File còn tên cũ?"}
        F -->|"còn"| ERR["Báo lỗi để model sửa lại"]
        F -->|"hết"| O["Đánh dấu bước done"]
        O --> I{"Số bước done = stop_after?"}
    end

    P -->|"saved"| K
    Q -->|"nội dung file"| K
    W -->|"written"| K
    ERR -->|"lỗi"| K
    I -->|"không: done"| K
    K -->|"LẶP LẠI: gọi model lượt tiếp theo"| G

    I -->|"đúng: bị ngắt giả lập"| E["Lưu log và bản sao state vào runs/"]
    X --> E
    E -->|"LẶP LẠI: sang lần 2"| L
    E -->|"sau lần 2"| Z["Kiểm tra cuối: file nào còn tên cũ?"]

    FILES[("work/*.py")] -.->|"đọc"| Q
    W ==>|"FILE ĐƯỢC SỬA Ở ĐÂY"| FILES
    P ==>|"lưu kế hoạch"| STATE[("work/state.json")]
    O ==>|"lưu tiến độ"| STATE
    STATE -.->|"đọc checkpoint"| S

    linkStyle 21,22,23,24,25,26 stroke:#d32f2f,stroke-width:3px
    linkStyle 29 stroke:#7b1fa2,stroke-width:3px
    style W fill:#ffe0b2,stroke:#e65100,color:#000
    style FILES fill:#ffe0b2,stroke:#e65100,color:#000
    style P fill:#c8e6c9,stroke:#2e7d32,color:#000
    style O fill:#c8e6c9,stroke:#2e7d32,color:#000
    style STATE fill:#c8e6c9,stroke:#2e7d32,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
```

Vòng 1, 2, 3 là thứ tự thường gặp do model chọn, code không ép. Sơ đồ bỏ qua nhánh `pause_turn` và các lỗi gọi tool khác (ví dụ sai tên file).

## Chạy lại

```powershell
python -m pytest -q
python plan_agent.py   # cần OPENROUTER_API_KEY trong biến môi trường
```

## Giới hạn

- Việc ngắt giữa chừng là giả lập (ném ngoại lệ sau bước thứ hai), không phải sự cố thật.
- Trong các lần thử đầu, model dừng hoặc chỉ lưu kế hoạch; phải ghi rõ danh sách file và yêu cầu làm luôn.
- `main()` xoá `work/` mỗi lần khởi động, nên chạy lại script thì làm từ đầu. Việc chạy tiếp từ checkpoint được chứng minh trong cùng một lần chạy script (hai hội thoại riêng).

Có AI (Claude Code) hỗ trợ.
