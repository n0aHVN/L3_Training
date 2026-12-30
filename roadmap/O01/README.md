# O01 · Orchestrator-workers vs. routing

Phân loại sự cố của một cửa hàng online có 5 hệ con. Router xem sự cố trước: loại rõ ràng thì giao **một** worker, loại mơ hồ thì chuyển cho lead lập kế hoạch và giao cho nhiều worker. Lý do chọn được viết trước khi đo. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| **Quyết định bằng văn bản, viết trước khi đo** | [ADR.md](ADR.md) |
| Router, lead, worker | [triage.py](triage.py) |
| 8 sự cố và đáp án | [cases.py](cases.py) |
| Log từng sự cố theo từng cách | [runs/](runs/), ví dụ [checkout](runs/chosen/checkout.jsonl) |
| Số đo | [results.json](results.json) |

## Kết quả (8 sự cố, mỗi cách một lần)

| Cách | Đúng | Token | Tổng thời gian |
|---|---|---|---|
| Chỉ routing | 5/8 | 17092 | 19,9 giây |
| Một agent đọc cả 5 log | 8/8 | 56257 | 17,4 giây |
| Orchestrator cho mọi việc | 8/8 | 66354 | 43,9 giây |
| **Cách đã chọn: routing, orchestrator khi phức tạp** | **8/8** | **35873** | 31,5 giây |

- **Đúng như dự đoán**: routing trượt cả 3 ca phức tạp; cách đã chọn đúng hơn routing và rẻ hơn orchestrator cho mọi việc.
- **So với một agent**: đúng bằng nhau, ít hơn 36% token, nhưng **chậm hơn**.
- **Phần tiết kiệm đến từ ca đơn giản** (khoảng 2100 so với 7000 token). Ở ca phức tạp, 4 worker tốn khoảng 8400 token, tức là một agent còn rẻ hơn. Nếu đa số sự cố là phức tạp thì nên chọn một agent.

## Đối chiếu DoD (module Orchestrator)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| G6.1 (O01): chọn routing hay orchestrator-workers, có lý do bằng văn bản | Đạt | `ADR.md`, bảng kết quả |
| Cổng của module: hơn cách đơn giản hơn trong cùng ngân sách | Đạt trên bộ 8 ca này | Hơn routing về số ca đúng; hơn một agent về token |

## Toàn bộ luồng chạy (cách đã chọn)

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>8 sự cố, mỗi sự cố có 5 log x 60 dòng"] --> L
    subgraph OUTER["VÒNG LẶP NGOÀI: triage.py, 8 ca x 4 cách = 32 lần"]
        L["Nhận một báo cáo sự cố"]
    end
    L --> RT["Router: 1 lượt gọi model, không có tool"]
    RT --> Q{"Trả về gì?"}
    Q -->|"tên một hệ con"| ONE["Giao 1 worker"]
    Q -->|"complex hoặc câu trả lời lạ"| LEAD["Lead: 1 lượt gọi model<br/>chọn hệ con cần kiểm tra"]
    LEAD --> CAP["Code bỏ tên lạ, bỏ trùng,<br/>cắt còn tối đa 4 việc"]
    CAP --> MANY["Giao tối đa 4 worker CÙNG LÚC"]
    ONE --> M
    MANY --> M
    subgraph WORKER["VÒNG LẶP TRONG: mỗi worker một context, agent.py, tối đa 3 lượt"]
        M["messages = [mục tiêu + một hệ con]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["Gọi model"]
        C --> R{"stop_reason?"}
        R -->|"tool_use: read_log"| T{"Log của hệ con được giao?"}
        T -->|"đúng"| RD["Trả về log"]
        T -->|"không"| DN["Từ chối"]
        RD --> K["Thêm kết quả tool vào messages"]
        DN --> K
        K -->|"LẶP LẠI: lượt tiếp theo"| G
    end
    R -->|"end_turn"| PV{"proven(): dòng ERROR<br/>được trích có thật?"}
    G -->|"hết"| EMPTY["Worker không có kết quả, ok = false"]
    PV -->|"có"| KEEP["Giữ phát hiện"]
    PV -->|"không"| DROP["Bỏ phát hiện"]
    KEEP --> S["Gộp phát hiện đã có bằng chứng"]
    DROP --> S
    EMPTY --> S
    S --> SC["So mã lỗi với đáp án"]
    SC ==> RES[("runs/, results.json")]
    RES -->|"LẶP LẠI (ngoài): ca hoặc cách tiếp theo"| L
    RES -->|"sau 32 lần"| Z["So 4 cách: số ca đúng, token, thời gian"]
    style MANY fill:#bbdefb,stroke:#1565c0,color:#000
    style KEEP fill:#c8e6c9,stroke:#2e7d32,color:#000
    style RES fill:#c8e6c9,stroke:#2e7d32,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style DN fill:#ffcdd2,stroke:#d32f2f,color:#000
    style DROP fill:#ffcdd2,stroke:#d32f2f,color:#000
    linkStyle 17 stroke:#d32f2f,stroke-width:3px
    linkStyle 27 stroke:#7b1fa2,stroke-width:3px
```

Xanh dương: worker song song. Xanh lá: được giữ và lưu. Đỏ: lặp lại trong worker hoặc bị loại. Tím: sang lần chạy tiếp theo. Ba cách còn lại dùng cùng các ô này: chỉ routing (ca phức tạp thì giao worker `db`), luôn đi qua lead, hoặc một agent đọc cả 5 log.

## Chạy lại

```bash
pip install -r requirements.txt
python -m pytest -q       # không gọi model
python triage.py          # dưới 1 phút, cần OPENROUTER_API_KEY và OPENROUTER_MODEL
```

## Giới hạn

- **Đã chạy lại một lần.** Lần đầu, cách "một agent" bị thiệt: prompt làm nó chỉ đọc 3 trên 5 log (đúng 5/8), và câu trích bị loại vì sai phút ở đầu dòng. Mình sửa prompt đó, nới phần so phút cho mọi cách, rồi chạy lại tất cả.
- Mỗi ca chỉ chạy một lần, log giả và ngắn (60 dòng). Log dài hơn sẽ bất lợi hơn cho một agent, nhưng bài này chưa đo.
- Có AI (Claude Code) hỗ trợ.
