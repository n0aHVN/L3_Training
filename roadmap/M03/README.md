# M03 · Synthesis & conflict resolution

Hai worker viết hai phía của một API, mỗi bên chỉ thấy tài liệu của mình: bên server đọc wiki cũ (2024, đơn vị **đô la**), bên client đọc schema mới (2026, đơn vị **cent**). Người gộp (`reconcile.py`) tìm xung đột trước khi gộp, quyết định theo bằng chứng, ghi lại quyết định rồi chạy test chung. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| **Nhật ký xung đột và quyết định** | [conflict_log.json](conflict_log.json) |
| Người gộp: tìm, quyết định, gộp, quay lui | [reconcile.py](reconcile.py) |
| Hai worker | [workers.py](workers.py), log ở [workers.jsonl](runs/workers.jsonl) |
| Hai tài liệu mâu thuẫn nhau | [wiki_2024.md](inputs/wiki_2024.md), [schema_2026.json](inputs/schema_2026.json) |
| Bằng chứng để quyết định và test chung | [recorded_response.json](project/recorded_response.json), [test_shared.py](project/test_shared.py) |
| Kết quả sau khi gộp | [server](runs/merged_server.py.txt), [client](runs/merged_client.py.txt), [API.md](runs/merged_API.md.txt) |

## Kết quả lần chạy thật

| Loại xung đột | Tìm thấy gì | Git có tự thấy không? |
|---|---|---|
| Sự thật (factual) | Server nói đô la, client nói cent | Không |
| Văn bản (textual) | Hai nhánh sửa cùng một dòng trong `API.md` | Có |
| Ngữ nghĩa (semantic) | `server.py` và `client.py` không đụng nhau, nhưng ghép lại thì 2 test chung trượt | Không |

**Quyết định: cent.** Phản hồi ghi lại từ dịch vụ có `amount` là 1250 cho giá 12.50 đô la, khớp với schema 2026. Đây là bằng chứng đo được, không phải bỏ phiếu hay chọn bên nói tự tin hơn.

Sau đó worker server làm lại **một lần** theo quyết định, hai nhánh được gộp và test chung đạt. Tag `before-merge` được tạo trước khi gộp để quay lui nếu test trượt.

## Đối chiếu DoD (module Multi-agent)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| G5.3 (M03): giải quyết xung đột bằng bằng chứng, ghi lại quyết định | Đạt | `decide()`, `conflict_log.json` (trường `evidence`, `reason`) |
| Cổng của module: kết quả gộp qua được test chung | Đạt | `shared_tests_failing: []` trong `conflict_log.json` |

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>wiki_2024.md: đô la<br/>schema_2026.json: cent<br/>project/: API.md, test chung, phản hồi đã ghi"] --> R0["Tạo repo git tạm, commit gốc"]
    R0 --> SV["Worker server<br/>chỉ thấy wiki_2024.md"]
    R0 --> CL["Worker client<br/>chỉ thấy schema_2026.json"]
    subgraph PROPOSE["workers.py: hai worker chạy CÙNG LÚC, không thấy nhau"]
        SV --> P["Mỗi bên trả về: đơn vị, câu trích, code"]
        CL --> P
        P --> OK{"Câu trích có thật<br/>và code an toàn?"}
    end
    OK -->|"không"| H["DỪNG: cần người xem"]
    OK -->|"có"| BR["Mỗi đề xuất một nhánh git"]
    subgraph FIND["find_conflicts(): thử trên nhánh trial, main không đổi"]
        BR --> F1{"Hai đơn vị khác nhau?"}
        F1 -->|"khác: xung đột sự thật"| F2{"Git gộp được không?"}
        F1 -->|"giống"| F2
        F2 -->|"không: xung đột văn bản"| F3{"Ghép code hai bên,<br/>test chung đạt?"}
        F2 -->|"được"| F3
    end
    F3 -->|"trượt: xung đột ngữ nghĩa"| D{"decide(): đơn vị nào khớp<br/>phản hồi đã ghi 12.50 → 1250?"}
    F3 -->|"đạt"| D
    REC[("recorded_response.json")] -.->|"bằng chứng"| D
    D -->|"không bên nào khớp"| H
    D -->|"cent: client đúng"| W{"Còn worker nào<br/>theo đơn vị sai?"}
    W -->|"LẶP LẠI: server làm lại đúng một lần,<br/>kèm quyết định và nguồn đúng"| RE["Đề xuất mới của server"]
    RE --> RC{"Đã theo quyết định?"}
    RC -->|"không"| H
    RC -->|"có"| TG["Tạo tag before-merge"]
    W -->|"không còn"| TG
    TG --> MG["Gộp từng nhánh vào main"]
    MG --> T{"Test chung đạt?"}
    T -->|"trượt"| RB["Quay lui về before-merge"]
    RB --> H
    T -->|"đạt"| DONE["Giữ kết quả gộp"]
    DONE ==> LOG[("conflict_log.json, runs/merged_*")]
    H ==>|"lý do dừng"| LOG
    style SV fill:#bbdefb,stroke:#1565c0,color:#000
    style CL fill:#bbdefb,stroke:#1565c0,color:#000
    style MG fill:#ffe0b2,stroke:#e65100,color:#000
    style DONE fill:#c8e6c9,stroke:#2e7d32,color:#000
    style LOG fill:#c8e6c9,stroke:#2e7d32,color:#000
    style TG fill:#c8e6c9,stroke:#2e7d32,color:#000
    style RB fill:#ffcdd2,stroke:#d32f2f,color:#000
    style H fill:#e1bee7,stroke:#7b1fa2,color:#000
    linkStyle 18 stroke:#d32f2f,stroke-width:3px
```

Xanh dương: hai worker song song. Cam: chỗ `main` thay đổi. Xanh lá: đã lưu. Đỏ: làm lại hoặc quay lui. Tím: cần người.

## Chạy lại

```bash
pip install -r requirements.txt   # cần có git
python -m pytest -q               # không gọi model
python reconcile.py               # vài giây, cần OPENROUTER_API_KEY và OPENROUTER_MODEL
```

## Giới hạn

- Xung đột được tạo có chủ đích bằng hai tài liệu mâu thuẫn; phản hồi đã ghi là dữ liệu giả.
- Người gộp ở đây là một script. Dự án thật nên có một người cụ thể chịu trách nhiệm quyết định.
- Mới xử lý một loại quyết định (đơn vị của `amount`). Khi không có bằng chứng đo được, script dừng và chờ người.
- Có AI (Claude Code) hỗ trợ.
