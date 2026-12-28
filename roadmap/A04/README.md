# A04 · Runtime và tool belt

Sửa một test đỏ bằng bộ tool nhỏ nhất. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Cấu hình runtime, danh sách tool, mức rủi ro và lý do | [runtime.json](runtime.json) |
| Runtime | [runtime.py](runtime.py), [agent.py](agent.py) |
| Log hai chế độ, có bước duyệt | [plan](runs/plan.jsonl), [execute](runs/execute.jsonl) |

## Kết quả

| Tool | Chế độ | Lý do |
|---|---|---|
| `list_files` | chỉ plan | Để biết có file nào; execute không cần vì kế hoạch đã nêu file |
| `read_file` | plan và execute | Cần để tìm nguyên nhân và sửa đúng chỗ |
| `write_file` | chỉ execute, phải duyệt | Cần để sửa; không sửa được file test |
| shell, xoá file, web | không cấp | Việc này không cần |

- Plan: nêu nguyên nhân và kế hoạch, không đổi file nào (3 lượt, 1395 token).
- Duyệt kế hoạch rồi mới execute; execute chỉ có 2 tool, ghi đúng `total.py` sau khi được duyệt, test qua (3 lượt, 1765 token).
- **Người duyệt:** chạy trên terminal thì script hỏi `y/n` hai lần (duyệt kế hoạch, duyệt từng lần ghi). Không có người thì trả lời là "không". Log ở đây chạy với `--scripted` nên ghi rõ `scripted approver`.
- Tự viết vòng lặp vì chỉ có 3 tool và một việc ngắn; cần tool sẵn, hook, subagent thì dùng harness.

## Đối chiếu DoD (module Agent)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| Cấu hình tool và chế độ quyền theo mức tối thiểu (A04) | Đạt | `runtime.json`, `make_run_tool()`, 7 test |

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>total.py bị lỗi, test_total.py<br/>TASK: test_total đang fail, 3 == 6<br/>runtime.json: system prompt, 2 chế độ, giới hạn"] --> P

    subgraph MODES["VÒNG LẶP NGOÀI: main trong runtime.py, chạy 2 lần"]
        P["Lần 1: PLAN<br/>tool: list_files, read_file<br/>đề bài: tìm nguyên nhân, chưa được sửa"]
        OKP{"Người duyệt kế hoạch?"}
        E["Lần 2: EXECUTE<br/>tool: read_file, write_file<br/>đề bài: làm đúng kế hoạch này"]
        OKP -->|"đồng ý"| E
    end

    P --> M
    E --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py, tối đa 8 lượt, 8000 token, 60 giây"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["Gửi messages và tools của chế độ cho model"]
        C --> R{"stop_reason?"}
        R -->|"tool_use"| G1
        K["Thêm kết quả tool vào messages"]
    end

    subgraph GATE["run_tool: make_run_tool, kiểm tra quyền mỗi lần gọi"]
        G1{"1. Tool có trong chế độ này?"}
        G1 -->|"có"| G2{"2. File có thật? Tool nào?"}
        G2 -->|"list_files"| R1["Trả về tên các file"]
        G2 -->|"read_file"| R2["Trả về nội dung file"]
        G2 -->|"write_file"| G3{"3. File .py, không phải file test?"}
        G3 -->|"đúng"| G4{"4. Người duyệt đồng ý ghi?"}
        G4 -->|"có"| W["GHI FILE, trả về written"]
        G1 -->|"không"| NO["PermissionError hoặc ValueError<br/>trả về cho model"]
        G2 -->|"file lạ"| NO
        G3 -->|"sai"| NO
        G4 -->|"không"| NO
    end

    R1 --> K
    R2 --> K
    W --> K
    NO --> K
    K -->|"LẶP LẠI: gọi model lượt tiếp theo"| G

    G -->|"hết"| X["Kết thúc với status"]
    R -->|"end_turn hoặc lý do khác"| X
    X --> LOG[("runs/plan.jsonl<br/>runs/execute.jsonl")]
    LOG -->|"LẶP LẠI (ngoài): sau PLAN, đưa kế hoạch cho người duyệt"| OKP
    OKP -->|"không"| STOP["Dừng, không đổi file nào"]
    LOG -->|"sau EXECUTE"| T{"Kiểm tra cuối:<br/>total([1, 2, 3]) == 6?"}

    ASK["ask_person(): terminal hỏi y/n<br/>--scripted: tự đồng ý và ghi rõ<br/>không có ai: trả lời không"] -.-> OKP
    ASK -.-> G4
    FILES[("files (trong bộ nhớ)")] -.->|"đọc"| R2
    W ==>|"FILE ĐƯỢC SỬA Ở ĐÂY"| FILES

    style P fill:#bbdefb,stroke:#1565c0,color:#000
    style E fill:#ffe0b2,stroke:#e65100,color:#000
    style W fill:#ffe0b2,stroke:#e65100,color:#000
    style FILES fill:#ffe0b2,stroke:#e65100,color:#000
    style OKP fill:#e1bee7,stroke:#7b1fa2,color:#000
    style G4 fill:#e1bee7,stroke:#7b1fa2,color:#000
    style NO fill:#ffcdd2,stroke:#d32f2f,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style T fill:#c8e6c9,stroke:#2e7d32,color:#000
    linkStyle 22 stroke:#d32f2f,stroke-width:3px
    linkStyle 26 stroke:#7b1fa2,stroke-width:3px
```

Xanh dương là chế độ chỉ đọc, cam là chỗ được sửa file, ô tím là chỗ người duyệt, mũi tên đỏ là vòng lặp, mũi tên tím là chuyển từ PLAN sang EXECUTE. EXECUTE là hội thoại mới, chỉ nhận đoạn chữ kế hoạch. Thứ tự gọi tool do model chọn.

## Chạy lại

```powershell
python -m pytest -q
python runtime.py              # hỏi bạn y/n; cần OPENROUTER_API_KEY và OPENROUTER_MODEL
python runtime.py --scripted   # tự đồng ý, ghi "scripted approver" vào log
```

## Giới hạn

- Log đi kèm dùng người duyệt giả lập; đường hỏi người thật được kiểm bằng test giả lập, chưa có log do người thật bấm.
- Người duyệt xem nội dung file mới, chưa xem dạng khác biệt (diff).

Có AI (Claude Code) hỗ trợ.
