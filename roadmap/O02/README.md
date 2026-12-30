# O02 · Concurrency and result aggregation

Ba worker quét ba phần của một web app (thư viện, cấu hình, quyền file), chạy song song tối đa hai worker một lúc và dùng chung một ngân sách. Khi một worker hỏng, kết quả vẫn được trả về với trạng thái `PARTIAL` và nêu rõ phần nào thiếu. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Mọi giới hạn và cách lùi khi chạm giới hạn | [config.json](config.json) |
| Ngân sách, thử lại, cầu dao ngắt mạch | [limits.py](limits.py) |
| Chia việc, chạy song song, gộp kết quả | [scan.py](scan.py) |
| Lần chạy bình thường và lần có lỗi cài sẵn | [healthy.jsonl](runs/healthy.jsonl), [worker_fails.jsonl](runs/worker_fails.jsonl) |
| Kết quả cuối | [results.json](results.json) |
| Test từng giới hạn | [test_o02.py](test_o02.py) |

## Kết quả hai lần chạy thật

| | Bình thường | Có lỗi cài sẵn |
|---|---|---|
| Trạng thái | `COMPLETE` | `PARTIAL` |
| Có kết quả | cả 3 | `dependencies`, `settings` |
| Thiếu | không | **`permissions`: hết thời gian, không trả lời** |
| Số lần thử lại | 0 | 2 |
| Thời gian | 2,4 giây | 12,0 giây |

Ở lần có lỗi, `settings` gặp lỗi 429 một lần, chờ đúng 1 giây theo `retry-after` rồi chạy được. `permissions` không bao giờ trả lời: thử lại một lần, sau đó hết ngân sách thử lại nên dừng.

## Năm ngân sách

| Ngân sách | Giới hạn | Khi chạm giới hạn |
|---|---|---|
| Thời gian | 45 giây | Không gọi thêm, trả phần đã xong, `PARTIAL` |
| Số lượt gọi model | 12 | như trên |
| Token | 20000 | như trên |
| Chi phí | 0,02 USD | như trên |
| Số nhánh | 3 worker, chạy cùng lúc tối đa 2 | Worker thừa không được mở và bị nêu tên |

Mỗi worker còn có giới hạn riêng: 12 giây, 3 lượt, tóm tắt tối đa 300 ký tự. Cả lần chạy chỉ được thử lại 2 lần (khoảng 17% của 12 lượt), và chỉ `Guard` được thử lại để các lớp không nhân số lần lên nhau.

## Đối chiếu DoD (module Orchestrator)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| G6.2 (O02): đủ 5 ngân sách, có cách lùi | Đạt | `config.json`, `Budget`, test `test_each_budget_ends_in_partial_and_is_named` cho từng ngân sách |
| G6.4: worker hỏng thì hệ thống vẫn trả phần còn lại | Đạt | `worker_fails` trong `results.json` nêu tên `permissions` |
| G6.5: chia việc có giới hạn song song, thời gian, lượt, tóm tắt ngắn, nêu tên việc hỏng | Đạt | `scan()`, `worker()`, 4 test tương ứng |
| Cổng của module: lùi đúng khi có lỗi cài sẵn | Đạt | `worker_fails.jsonl` |

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>3 phần cần quét, config.json"] --> B["scan(): tạo 1 Budget, 1 Breaker, 1 Guard<br/>dùng chung cho mọi worker"]
    B --> BR{"Còn ngân sách nhánh?"}
    BR -->|"hết"| NS["Không mở worker này"]
    BR -->|"còn"| SEM["Chờ chỗ trống: tối đa 2 worker CÙNG LÚC"]
    SEM --> M
    subgraph WORKER["VÒNG LẶP TRONG: mỗi worker một context, agent.py, 12 giây, 3 lượt"]
        M["messages = [phần cần quét]"] --> G{"Worker còn lượt và thời gian?"}
        G -->|"còn"| BK
        subgraph GUARD["Guard trong limits.py: nơi DUY NHẤT được thử lại"]
            BK{"Cầu dao đang ngắt?"} -->|"không"| BD{"Còn thời gian, lượt,<br/>token, chi phí chung?"}
            BD -->|"còn"| C["Gọi model, có giới hạn thời gian"]
            C --> E{"Có lỗi?"}
            E -->|"có"| KIND{"Lỗi tạm thời, còn lượt thử lại<br/>và còn thời gian?"}
            KIND -->|"có"| WAIT["Chờ theo retry-after,<br/>hoặc 0,5 → 1 → 2 giây có ngẫu nhiên"]
            WAIT -->|"LẶP LẠI: thử lại"| BK
        end
        E -->|"không"| BOOK["Ghi token và chi phí đã dùng"]
        BOOK --> R{"stop_reason?"}
        R -->|"LẶP LẠI: chưa xong, lượt tiếp theo"| G
    end
    BK -->|"đang ngắt"| FAIL["Worker hỏng, ghi lý do"]
    BD -->|"hết: nêu tên ngân sách"| FAIL
    KIND -->|"không"| FAIL
    G -->|"hết"| FAIL
    R -->|"end_turn"| SUM["Tóm tắt tối đa 300 ký tự"]
    SUM --> J["Gộp: đợi mọi worker"]
    FAIL --> J
    NS --> J
    J --> ST{"Có phần nào thiếu?"}
    ST -->|"không"| COM["COMPLETE"]
    ST -->|"có"| PAR["PARTIAL + tên phần thiếu và lý do"]
    COM ==> RES[("results.json, runs/")]
    PAR ==> RES
    style SEM fill:#bbdefb,stroke:#1565c0,color:#000
    style SUM fill:#c8e6c9,stroke:#2e7d32,color:#000
    style COM fill:#c8e6c9,stroke:#2e7d32,color:#000
    style RES fill:#c8e6c9,stroke:#2e7d32,color:#000
    style WAIT fill:#ffcdd2,stroke:#d32f2f,color:#000
    style FAIL fill:#ffcdd2,stroke:#d32f2f,color:#000
    style NS fill:#ffcdd2,stroke:#d32f2f,color:#000
    style PAR fill:#ffe0b2,stroke:#e65100,color:#000
    linkStyle 12,15 stroke:#d32f2f,stroke-width:3px
```

Xanh dương: chạy song song. Xanh lá: có kết quả. Đỏ: thử lại hoặc hỏng. Cam: trả về một phần. Worker không có tool nào, nên bình thường chỉ cần một lượt.

## Chạy lại

```bash
pip install -r requirements.txt
python -m pytest -q       # không gọi model
python scan.py            # khoảng 12 giây, cần OPENROUTER_API_KEY và OPENROUTER_MODEL
```

## Giới hạn

- Hai lỗi (không trả lời, 429) do code cài vào trước model thật; cầu dao ngắt mạch và 5 ngân sách chỉ được kiểm bằng model giả trong test.
- Ngân sách được kiểm **trước** mỗi lượt gọi, nên token và chi phí có thể vượt một chút do các lượt đang chạy dở.
- Giá trong `config.json` là giả định, chỉ dùng khi nhà cung cấp không trả về chi phí.
- Các worker chỉ đọc nên thử lại là an toàn. Việc có ghi dữ liệu thì cần thêm idempotency key như ở A02.
- Có AI (Claude Code) hỗ trợ.
