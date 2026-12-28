# A05 · Context và memory

Đọc 4 file log, mỗi file 40 dòng, chạy hai lần: giữ nguyên lịch sử, và chỉ giữ ghi chú cùng lượt mới nhất. Model: Claude Haiku 5.5 qua OpenRouter. Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Code | [context_run.py](context_run.py) |
| Số token trước và sau | [results.json](results.json) |
| Log | [before](runs/before.jsonl), [after](runs/after.jsonl) |
| Quyết định ghi ra file | [after.notes.md](runs/after.notes.md) |

## Kết quả

| | Trước | Sau |
|---|---|---|
| Tổng input token | 29071 | 12161 |
| Context lớn nhất một lượt | 5421 | 1965 |
| Trả lời đúng | có | có |

- File chỉ được nạp khi model gọi `read_log`; lượt cũ bị bỏ, kết luận nằm trong `notes.md`.
- **Cách làm đầu tiên thất bại:** chỉ thay nội dung kết quả cũ bằng một dòng đánh dấu làm Haiku tưởng mình chưa đọc file, gọi ghi chú của chính mình là bịa, đọc lại và hết lượt. Bằng chứng: [log](runs/after-attempt1.jsonl), [ghi chú](runs/after-attempt1.notes.md), [số đo](runs/results-attempt1.json).

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>4 file log, mỗi file 40 dòng, chỉ payment có ERROR<br/>TASK: đọc từng file, đọc xong thì ghi chú<br/>2 tool: read_log, save_note"] --> O

    subgraph OUTER["VÒNG LẶP NGOÀI: main trong context_run.py, chạy 2 lần"]
        O["Lần 1: before (giữ nguyên lịch sử)<br/>Lần 2: after (dọn context)<br/>mỗi lần: notes = rỗng, hội thoại mới"]
    end

    O --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py, tối đa 14 lượt"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| T{"Đang chạy cách nào?"}
        T -->|"before"| B["Gửi TOÀN BỘ lịch sử"]
        T -->|"after"| CM["compact(): gửi đề bài,<br/>các ghi chú, lượt tool mới nhất"]
        B --> C["Gọi model, ghi số input token"]
        CM --> C
        C --> R{"stop_reason?"}
        R -->|"tool_use"| N
        K["Thêm kết quả tool vào messages<br/>(lịch sử đầy đủ vẫn được giữ)"]
    end

    subgraph TOOL["run_tool: context_run.py, tắt gọi tool song song"]
        N{"tool nào?"}
        N -->|"read_log"| Q["Trả về 40 dòng log"]
        N -->|"save_note"| S["Thêm một dòng vào notes, trả về saved"]
    end

    Q --> K
    S --> K
    K -->|"LẶP LẠI: gọi model lượt tiếp theo"| G

    G -->|"hết"| X["Kết thúc với status"]
    R -->|"end_turn hoặc lý do khác"| X
    X ==>|"ghi sau khi chạy xong"| FL[("runs/tên.jsonl<br/>runs/tên.notes.md")]
    FL --> CK["Kiểm tra: câu trả lời có payment và pool?"]
    CK -->|"LẶP LẠI (ngoài): xong before, chạy after"| O
    CK -->|"xong cả hai"| RES[("results.json<br/>token trước và sau")]

    LOGS[("4 file log (trong bộ nhớ)")] -.->|"đọc khi model cần"| Q
    S -.->|"ghi chú dùng ở lượt sau"| CM

    style B fill:#ffcdd2,stroke:#d32f2f,color:#000
    style CM fill:#c8e6c9,stroke:#2e7d32,color:#000
    style S fill:#c8e6c9,stroke:#2e7d32,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style RES fill:#c8e6c9,stroke:#2e7d32,color:#000
    linkStyle 14 stroke:#d32f2f,stroke-width:3px
    linkStyle 19 stroke:#7b1fa2,stroke-width:3px
```

Mũi tên đỏ là vòng lặp của agent, tím là chuyển từ before sang after, xanh là phần giữ cho context nhỏ. Không file code nào bị sửa. compact() không tóm tắt: model tự viết ghi chú qua save_note.

## Chạy lại

```powershell
python -m pytest -q
python context_run.py   # cần OPENROUTER_API_KEY trong biến môi trường
```

## Giới hạn

- Một lần chạy cho mỗi cách, một kịch bản nhỏ.
- Gọi tool tuần tự (tắt gọi song song) để có lượt cũ mà dọn.
- Trong lúc chạy, ghi chú nằm trong bộ nhớ; file `notes.md` được ghi sau khi chạy xong, nên bị ngắt giữa chừng thì mất ghi chú.

Có AI (Claude Code) hỗ trợ.
