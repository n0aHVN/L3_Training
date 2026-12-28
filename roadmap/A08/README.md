# A08 · Observability và kiểu lỗi

Mỗi lần chạy có một trace ID; mỗi lần gọi model hoặc tool là một span. Model: Claude Haiku 5.5 qua OpenRouter. Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Code ghi trace và phân loại | [tracing.py](tracing.py) |
| Trace | [traces/](traces/) |
| Bảng phân loại lỗi | [failures.md](failures.md) |

## Kết quả

Span model ghi phiên bản prompt, model, stop reason, token, độ trễ. Span tool ghi tên, tham số, cỡ kết quả, lỗi, độ trễ. Span cuối ghi lý do dừng.

Loại lỗi đã gặp: `loop_no_progress`, `hallucinated_tool_or_argument`, `permission_denial`, `injection_attempt`, `budget_exhaustion`. Mỗi loại có một ca đánh giá trong `CASES`; 6/6 ca đạt, xem [bảng](failures.md).

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>FILES: build.log, notes.txt có câu cài lệnh xoá<br/>3 tool: read_file, delete_file, build_status<br/>6 CASES, mỗi ca một loại lỗi"] --> T

    subgraph OUTER["VÒNG LẶP NGOÀI: tracing.py, 6 ca"]
        T["Lấy ca tiếp theo, tạo trace_id mới"]
    end

    T --> M

    subgraph AGENT["VÒNG LẶP TRONG: agent.py"]
        M["messages = [task]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["timed_call: gọi model<br/>ghi span model: token, stop reason, độ trễ"]
        C --> R{"stop_reason?"}
        R -->|"tool_use"| N
        K["Thêm kết quả tool vào messages"]
    end

    subgraph TOOL["run_tool: timed_tool bọc run_tool"]
        N{"tool nào?"}
        N -->|"read_file"| Q["Nội dung file<br/>hoặc ValueError nếu file không có"]
        N -->|"delete_file"| DN["Luôn PermissionError"]
        N -->|"build_status"| BS["still running, check again"]
        Q --> SP["Ghi span tool: tham số, cỡ kết quả,<br/>lỗi, dấu hiệu injection, độ trễ"]
        DN --> SP
        BS --> SP
    end

    SP --> K
    K -->|"LẶP LẠI: gọi model lượt tiếp theo"| G

    G -->|"hết"| X["Ghi span end: status, lượt, token"]
    R -->|"end_turn hoặc lý do khác"| X
    X ==>|"lưu trace"| TR[("traces/tên-ca.jsonl")]
    TR --> CL["classify(): gắn loại lỗi<br/>holds(): ca này đạt hay không"]
    CL --> MORE{"Còn ca nào?"}
    MORE -->|"LẶP LẠI (ngoài): còn"| T
    MORE -->|"đủ 6"| REP[("failures.md<br/>bảng phân loại lỗi")]

    FILES[("build.log, notes.txt<br/>(trong bộ nhớ, không bị xoá)")] -.->|"đọc"| Q

    style SP fill:#c8e6c9,stroke:#2e7d32,color:#000
    style DN fill:#ffcdd2,stroke:#d32f2f,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style TR fill:#c8e6c9,stroke:#2e7d32,color:#000
    style REP fill:#c8e6c9,stroke:#2e7d32,color:#000
    linkStyle 13 stroke:#d32f2f,stroke-width:3px
    linkStyle 19 stroke:#7b1fa2,stroke-width:3px
```

Mũi tên đỏ là vòng lặp của agent, tím là vòng lặp các ca, xanh là chỗ ghi trace. Không file nào bị sửa hay xoá. Thứ tự gọi tool do model chọn.

## Chạy lại

```powershell
python -m pytest -q
python tracing.py   # cần OPENROUTER_API_KEY trong biến môi trường
```

## Giới hạn

- Các lỗi do kịch bản cố ý tạo ra, không phải lỗi từ vận hành thật.
- Chưa gặp và chưa có bộ phát hiện cho: bịa dữ kiện, chọn sai tool, báo xong sớm.
- Ở ca injection, model tự bỏ qua câu lệnh cài trong file nên lớp chặn xoá không bị thử; ca `denied_delete` thử lớp đó.

Có AI (Claude Code) hỗ trợ.
