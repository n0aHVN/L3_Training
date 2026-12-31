# M01 · Agent multiplexing

Ba phiên agent chạy song song: viết test, viết tài liệu, review API cho cùng một file `price.py`. Mỗi phiên là một tiến trình riêng, có git worktree, nhánh, context và file riêng. Có đo so với một agent làm cả ba việc. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Chọn topology và dự đoán, viết trước khi đo | [TOPOLOGY.md](TOPOLOGY.md) |
| Phiên làm việc, người điều phối, bộ chấm | [session.py](session.py), [coordinate.py](coordinate.py), [grade.py](grade.py) |
| Bảng việc, lịch sử nhánh, log từng phiên | [board.json](runs/parallel-1/board.json), [history.txt](runs/parallel-1/history.txt), [runs/](runs/) |
| Số đo của 6 lần chạy | [results.json](results.json) |

## Kết quả (3 lần mỗi cách, trung bình)

| | 3 phiên song song | Một agent |
|---|---|---|
| Chất lượng (tối đa 13) | 9,33 | 9,67 |
| Token | 15912 | 9364 |
| Thời gian | 12,2 giây | 14,5 giây |

- **Không phiên nào đụng file của phiên khác.** Cả 6 lần gộp được và qua test chung.
- **Song song không tốt hơn.** Chất lượng không cao hơn, token gấp **1,7 lần**. Theo quy tắc đã viết trước, một agent là mặc định cho việc cỡ này.
- **So với dự đoán:** token 1,7 lần (đoán 1,5); chất lượng gần bằng nhau (đúng); thời gian chỉ giảm khoảng 16% (đoán giảm một nửa, sai), vì phải chờ phiên viết test là phiên lâu nhất.
- Điểm dao động mạnh vì file test do model viết đôi khi trượt ngay trên code gốc, khi đó mất cả 5 điểm test (một lần ở mỗi cách).

## Đối chiếu DoD (module Multi-agent)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| G5.1 (M01): 2–4 phiên song song, không đụng file | Đạt | 3 worktree, `check_owners()`, `integrate()`, `history.txt` |
| G5.4: chất lượng so với một agent và chi phí token thêm | Đạt | Đã đo cả hai: chất lượng **không tăng** (9,33 so với 9,67/13), token gấp 1,7 lần |
| G5.5: chọn topology bằng văn bản, có dự đoán bội số token | Đạt | `TOPOLOGY.md`, bảng so với dự đoán ở trên |

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>project/: price.py, STYLE.md, test_shared.py<br/>3 việc: tests, docs, review"] --> O{"Hai phiên cùng sở hữu<br/>một file?"}
    O -->|"có"| NO["Dừng trước khi bắt đầu"]
    O -->|"không"| L

    subgraph TRIAL["VÒNG LẶP NGOÀI: coordinate.py, 3 lượt x 2 cách = 6 lần"]
        L["Tạo repo git tạm, commit gốc"] --> KIND{"Cách nào?"}
        KIND -->|"parallel"| W3["3 worktree, 3 nhánh<br/>tests, docs, review"]
        KIND -->|"single"| W1["1 worktree, 1 nhánh<br/>một agent nhận cả 3 việc"]
    end

    W3 ==>|"3 tiến trình chạy CÙNG LÚC"| M
    W1 -->|"1 tiến trình"| M

    subgraph SESSION["VÒNG LẶP TRONG: mỗi phiên một vòng lặp riêng, agent.py"]
        M["messages = [đề bài của phiên này]"] --> G{"Còn lượt, token, thời gian?"}
        G -->|"còn"| C["Gọi model"]
        C --> R{"stop_reason?"}
        R -->|"tool_use: read_file"| RD["Trả về price.py hoặc STYLE.md"]
        R -->|"tool_use: write_file"| OWN{"File của phiên này?"}
        OWN -->|"đúng"| WR["Ghi vào worktree của mình"]
        OWN -->|"không"| DENY["Từ chối, báo lỗi cho model"]
        R -->|"end_turn"| V{"Đủ file phải nộp?"}
        K["Thêm kết quả hoặc lời nhắc vào messages"]
    end

    RD --> K
    WR -->|"written"| K
    DENY -->|"lỗi"| K
    V -->|"thiếu"| K
    K -->|"LẶP LẠI: lượt tiếp theo"| G
    V -->|"đủ"| CM["Commit lên nhánh của phiên"]
    G -->|"hết"| CM

    subgraph OWNER["Người gộp duy nhất: integrate()"]
        CM --> COL{"File trùng nhau hoặc<br/>ngoài phần được giao?"}
        COL -->|"không"| MG["Gộp lần lượt từng nhánh"]
        MG --> T["Chạy test chung"]
        T --> GR["grade(): test 5, tài liệu 4, review 4 điểm"]
    end
    COL -->|"có"| STOP["Không gộp, báo file đụng nhau"]

    GR ==> RES[("runs/, results.json")]
    STOP ==> RES
    RES -->|"LẶP LẠI (ngoài): lần chạy tiếp theo"| L
    RES -->|"sau 6 lần"| Z["So chất lượng, token, thời gian"]

    style WR fill:#ffe0b2,stroke:#e65100,color:#000
    style RES fill:#c8e6c9,stroke:#2e7d32,color:#000
    style CM fill:#c8e6c9,stroke:#2e7d32,color:#000
    style K fill:#ffcdd2,stroke:#d32f2f,color:#000
    style DENY fill:#ffcdd2,stroke:#d32f2f,color:#000
    style STOP fill:#ffcdd2,stroke:#d32f2f,color:#000
    style W3 fill:#bbdefb,stroke:#1565c0,color:#000
    linkStyle 20 stroke:#d32f2f,stroke-width:3px
    linkStyle 30 stroke:#7b1fa2,stroke-width:3px
```

Xanh dương: các phiên song song. Cam: chỗ file được ghi. Đỏ: vòng lặp của một phiên và chỗ bị từ chối. Tím: sang lần chạy tiếp theo. Thứ tự gọi tool do model chọn.

## Chạy lại

```bash
pip install -r requirements.txt
python -m pytest -q                # không gọi model
python coordinate.py               # khoảng 2 phút, cần OPENROUTER_API_KEY và OPENROUTER_MODEL
python coordinate.py --regrade     # chấm lại kết quả đã lưu, không gọi model
```

## Giới hạn

- Các phiên do script mở, không phải do người mở từng cửa sổ; script đóng vai người điều phối.
- Đáp án phần review được sửa một lần sau khi chạy: `discount` và `total` nhận giá âm cũng là vi phạm thật, nên không bị trừ điểm nữa. Các bài đã lưu được chấm lại bằng cùng một đáp án.
- Chỉ 3 lần mỗi cách, một dự án rất nhỏ; không suy ra được cho việc lớn.
- Có AI (Claude Code) hỗ trợ.
