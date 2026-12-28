# A05 · Context và memory

Đọc 4 file log, mỗi file 40 dòng. So sánh giữ nguyên lịch sử với giữ context trong ngân sách, rồi cắt giữa chừng và chạy tiếp chỉ bằng memory. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Code | [context_run.py](context_run.py), [memory.py](memory.py), [agent.py](agent.py) |
| Số token của 4 lần chạy | [results.json](results.json) |
| Log | [before](runs/before.jsonl), [after](runs/after.jsonl), [cut](runs/cut.jsonl), [resume](runs/resume.jsonl) |
| Memory dài hạn | [demo-cut.json](memory/demo-cut.json), [demo-cut.notes.md](memory/demo-cut.notes.md) |

## Kết quả

| Lần chạy | Tổng input token | Context lớn nhất | Đọc từ cache | Kết quả |
|---|---|---|---|---|
| before: giữ hết | 24154 | 4548 | 19456 | đọc 4 file, đúng |
| after: dọn ở 75% | 16004 | 3486 | 8960 | đọc 4 file, đúng |
| cut: bị cắt sau 4 lượt | 5716 | 2427 | 3840 | mới đọc `auth`, `cart`; đã lưu 2 ghi chú |
| resume: ngữ cảnh mới | 8890 | 2674 | 5888 | chỉ đọc `payment`, `mail`, trả lời đúng |

- **Ngân sách context:** giới hạn demo 4000 token, chỉ dọn khi lượt trước đạt 75%. Ở `after`, lượt 6 đạt 3486 nên lượt 7 bỏ các lượt cũ và giữ ghi chú: từ 3486 xuống 738 token.
- **Prefix ổn định:** system prompt và tool không đổi giữa các lượt, nên provider cache được. Dọn context làm phần cache phía sau mất, nên số token đọc từ cache ở `after` thấp hơn `before`.
- **Memory:** ghi ra file ngay mỗi lần `save_note`; mỗi người dùng một file; lưu lại cùng khoá thì cập nhật; có nguồn và ngày; chuỗi giống khoá hoặc mật khẩu bị từ chối.
- **Cách làm đầu tiên thất bại** (đo bằng Claude Haiku 5.5): chỉ thay nội dung kết quả cũ bằng một dòng đánh dấu làm model tưởng chưa đọc file, đọc lại và hết lượt. Bằng chứng: [log](runs/after-attempt1.jsonl), [ghi chú](runs/after-attempt1.notes.md), [số đo](runs/results-attempt1.json).

## Đối chiếu DoD (module Agent)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| Lưu tiến độ để ngữ cảnh mới chạy tiếp (A05) | Đạt | `cut`, `resume` |
| AG 05: ngân sách context, dọn kết quả cũ, prefix ổn định | Đạt | `compact()`, `results.json` |
| AG 08: memory qua tool, theo người dùng, cập nhật, có nguồn và ngày, không lưu bí mật | Đạt | `memory.py`, `test_a05.py` |

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>4 file log, chỉ payment có ERROR<br/>2 tool: read_log, save_note<br/>giới hạn 4000 token, dọn ở 75%"] --> O

    subgraph OUTER["VÒNG LẶP NGOÀI: main trong context_run.py, 4 lần"]
        O["before, after, cut (4 lượt), resume<br/>mỗi lần một hội thoại mới"] --> HAS{"memory đã có ghi chú?"}
        HAS -->|"chưa"| T1["task = TASK"]
        HAS -->|"có (resume)"| T2["task = resume_task:<br/>ghi chú và các file còn thiếu"]
    end

    T1 --> M
    T2 --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py, tối đa 14 lượt"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| Z{"Cách chạy có dọn context<br/>và lượt trước đạt 75%?"}
        Z -->|"chưa đến ngưỡng, hoặc before"| B["Gửi lịch sử hiện có"]
        Z -->|"đạt ngưỡng"| CM["compact(): bỏ lượt cũ<br/>giữ đề bài, ghi chú, các lượt từ điểm cắt"]
        B --> C["Gọi model (system và tools không đổi)<br/>ghi số input token và token đọc cache"]
        CM --> C
        C --> R{"stop_reason?"}
        R -->|"tool_use"| N
        K["Thêm kết quả tool vào messages"]
    end

    subgraph TOOL["run_tool: context_run.py, tắt gọi tool song song"]
        N{"tool nào?"}
        N -->|"read_log"| Q["Trả về 40 dòng log"]
        N -->|"save_note"| SEC{"Giống khoá hay mật khẩu?"}
        SEC -->|"có"| NO["Từ chối, không lưu"]
        SEC -->|"không"| S["Memory.save: cập nhật theo tên file<br/>kèm nguồn và ngày"]
    end

    Q --> K
    NO --> K
    S --> K
    K -->|"LẶP LẠI: gọi model lượt tiếp theo"| G

    G -->|"hết (cut: sau 4 lượt)"| X["Kết thúc với status"]
    R -->|"end_turn hoặc lý do khác"| X
    X ==>|"lưu log"| FL[("runs/tên.jsonl")]
    FL --> CK["Ghi token, file đã đọc, đúng hay sai"]
    CK -->|"LẶP LẠI (ngoài): lần chạy tiếp theo"| O
    CK -->|"xong cả 4"| RES[("results.json")]

    LOGS[("4 file log (trong bộ nhớ)")] -.->|"đọc khi model cần"| Q
    S ==>|"ghi ngay"| MEM[("memory/người-dùng.json<br/>và notes.md")]
    MEM -.->|"đọc"| HAS
    MEM -.->|"ghi chú đưa vào đầu"| CM

    style Z fill:#c8e6c9,stroke:#2e7d32,color:#000
    style CM fill:#c8e6c9,stroke:#2e7d32,color:#000
    style S fill:#c8e6c9,stroke:#2e7d32,color:#000
    style MEM fill:#c8e6c9,stroke:#2e7d32,color:#000
    style NO fill:#ffcdd2,stroke:#d32f2f,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    linkStyle 21 stroke:#d32f2f,stroke-width:3px
    linkStyle 26 stroke:#7b1fa2,stroke-width:3px
```

Mũi tên đỏ là vòng lặp của agent, mũi tên tím là sang lần chạy tiếp theo, xanh là phần giữ cho context nhỏ. Không file code nào bị sửa. `compact()` không tóm tắt: model tự viết ghi chú qua `save_note`.

## Chạy lại

```powershell
python -m pytest -q
python context_run.py   # cần OPENROUTER_API_KEY và OPENROUTER_MODEL trong biến môi trường
```

## Giới hạn

- Mỗi cách chạy một lần, một kịch bản nhỏ; giới hạn 4000 token là số demo, không phải cửa sổ thật của model.
- Dọn context là bỏ lượt cũ và giữ ghi chú. File đã đọc mà chưa ghi chú sẽ mất khỏi context.
- Lọc bí mật bằng regex nên không bắt được mọi dạng.
- Gọi tool tuần tự (tắt gọi song song) để có lượt cũ mà dọn.

Có AI (Claude Code) hỗ trợ.
