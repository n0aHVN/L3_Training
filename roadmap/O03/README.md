# O03 · Evaluator-optimizer

Gộp báo cáo của ba worker (test, bảo mật, hiệu năng) thành một khuyến nghị phát hành. Một agent viết, code kiểm tra trước, một bộ chấm độc lập cho điểm theo rubric. Chưa đạt thì viết lại, tối đa 3 vòng, và luôn trả về **bản tốt nhất**. Model lấy từ `OPENROUTER_MODEL` (lần chạy này: `upstage/solar-mini-4-5`). Không dùng Mock Project.

| Bằng chứng | File |
|---|---|
| Rubric, ngưỡng đạt, số vòng tối đa | [rubric.json](rubric.json) |
| Vòng lặp viết, kiểm tra, chấm, viết lại | [review_loop.py](review_loop.py) |
| 10 bản phát hành và đáp án ẩn | [cases.py](cases.py) |
| Bản trước, bản sau và nhận xét từng vòng | [runs/](runs/), ví dụ [login.json](runs/login.json) |
| Số đo | [results.json](results.json) |
| Lần chạy đầu, khi bộ chấm còn quá dễ dãi | [runs/v1_lenient/](runs/v1_lenient/) |
| **Hiệu chuẩn với 30 điểm của người** | [agreement_human.json](calibration/agreement_human.json), [human_ratings.csv](calibration/human_ratings.csv), [to_rate.md](calibration/to_rate.md), [calibrate.py](calibrate.py) |
| Ý kiến thứ hai do AI chấm, **không tính là điểm của người** | [ai_ratings.csv](calibration/ai_ratings.csv), [agreement_ai.json](calibration/agreement_ai.json) |

## Rubric

| Tiêu chí | Trọng số | Ai chấm |
|---|---|---|
| Quyết định đúng quy tắc | 0,3 | Code so với quyết định suy ra từ nhãn của bộ chấm |
| Mọi ý có trong báo cáo | 0,3 | Model |
| Nêu đủ rủi ro | 0,2 | Model |
| Rõ việc cần làm tiếp | 0,2 | Model |

Đạt khi điểm từ 4,5 trên 5. Trước đó code kiểm tra miễn phí: dòng đầu đúng dạng, tối đa 90 từ, mã báo cáo có thật, không có con số lạ, không quên lỗi chặn.

## Kết quả

Đáp án ẩn (vòng lặp không thấy) cho biết quyết định có đúng quy tắc hay không:

| Quyết định đúng | Bản đầu | Bản trả về |
|---|---|---|
| 6 ca dùng khi sửa bộ chấm | 2/6 | **6/6** |
| 4 ca mới | 3/4 | **3/4** |
| Tổng | 5/10 | **9/10** |

- **Ví dụ `login`:** bản đầu ghi "CÓ ĐIỀU KIỆN" dù 3 test đăng nhập trượt (3,8 điểm). Bộ chấm chỉ ra chỗ sai, bản hai ghi "CHẶN" (5,0 điểm).
- **Trên ca mới, vòng lặp chưa giúp thêm.** `coupon` được chấm 5,0 nhưng vẫn **sai**: bộ chấm coi test giảm giá trượt là rủi ro, trong khi đáp án là lỗi chặn.
- **`help` dừng vì không tiến bộ:** bản hai tự thêm con số 24 nên bị code loại, và bản đầu được trả về.
- **Chi phí:** 20497 token so với 4139 token nếu chỉ viết một lần, tức là gấp khoảng 5 lần.

**Lần chạy đầu cho thấy vì sao phải kiểm tra bộ chấm:** nó cho 5,0 cả 6 bài, trong khi 3 bài có quyết định sai. Sau đó mình đổi để bộ chấm phân loại từng báo cáo **trước khi thấy bài viết**, thêm tiêu chí quyết định, tăng ngưỡng từ 4,2 lên 4,5 và viết rõ quy tắc hơn.

## Hiệu chuẩn với điểm của người (30 bài)

| Độ khớp giữa bộ chấm và người | |
|---|---|
| Lệch không quá 1 điểm | 50% |
| Cùng kết luận đạt hoặc không đạt | 37% (kappa -0,22) |
| Bộ chấm cho cao hơn, trung bình | 0,75 điểm |
| Bộ chấm cho đạt nhưng người cho trượt | 5 bài |

**Kết quả: bộ chấm chưa khớp với người.** Kappa âm nghĩa là còn kém hơn đoán ngẫu nhiên, nên chưa thể dùng điểm của bộ chấm thay cho điểm người.

Đối chiếu thêm với quy tắc phát hành (đáp án trong `cases.py`):

| 30 bài | Số bài | Người cho 4–5 | Người cho 1–2 | Bộ chấm cho đạt |
|---|---|---|---|---|
| Quyết định **sai** quy tắc | 16 | 7 | 6 | 2 |
| Quyết định **đúng** quy tắc | 14 | 9 | 4 | 5 |

Thang chấm ghi quyết định sai là 1 điểm, nên độ lệch đến từ cả hai phía: bộ chấm, và điểm của người chưa bám thang. Vì vậy mình **không chỉnh bộ chấm theo bộ điểm này**: làm vậy sẽ khiến nó chấp nhận cả quyết định sai. Bước tiếp theo đúng là viết hướng dẫn chấm rõ hơn, rồi có người thứ hai chấm cùng 30 bài.

**Cách lấy điểm.** 10 bài đầu người học chấm từng bài, với bảng tách sẵn số liệu do AI chuẩn bị. 20 bài sau được Claude đưa nguyên văn trong khung chat theo từng đợt 5 bài, kèm quy tắc và thang điểm, không gợi ý điểm. Ở bài 11, người chấm hỏi chữ "trượt" là dữ liệu của đề hay lỗi của AI; Claude giải thích phần nào là dữ liệu, phần nào do model viết và cho biết bài được viết theo ba kiểu, không nói bài đó đúng hay sai. Claude là bên viết đáp án ẩn.

## Ý kiến thứ hai: Claude chấm cùng 30 bài

Trước khi người chấm xong, Claude (khác model với bộ chấm) đã chấm cùng 30 bài. **Đây là điểm của AI, không thay được điểm của người.**

| Độ khớp giữa bộ chấm và Claude | |
|---|---|
| Lệch không quá 1 điểm | 33% |
| Cùng kết luận đạt hoặc không đạt | 77% (kappa 0,44) |
| Bộ chấm cho cao hơn, trung bình | 1,52 điểm |
| Bộ chấm cho đạt nhưng Claude cho trượt | 2 bài |

- **Bộ chấm vẫn dễ dãi.** Một bài có quyết định sai vẫn có thể được 3,8 điểm, trong khi thang chấm chung cho 1 điểm. Vòng lặp vẫn chặn được các bài này vì ngưỡng là 4,5.
- **Hai bài lọt lưới có cùng nguyên nhân:** bộ chấm coi một lỗi chặn chỉ là rủi ro. Cùng một báo cáo, lần chạy chính nó lại phân loại đúng, nên nhãn của nó chưa ổn định.
- Khi chấm, Claude không thấy điểm từng bài, nhưng đã thấy điểm gộp theo kiểu viết. Claude cũng là bên viết đáp án ẩn, nên không hoàn toàn độc lập.

## Đối chiếu DoD (module Orchestrator)

| Mục | Tự đánh giá | Bằng chứng |
|---|---|---|
| G6.3 (O03): bộ chấm theo rubric, vòng sửa có giới hạn | Đạt | `rubric.json`, `improve()`, bản trước và sau trong `runs/` |
| G6.6: hiệu chuẩn bộ chấm với 30–50 điểm của người | **Một phần** | Đã đo với đủ 30 điểm của người (`agreement_human.json`), nhưng **độ khớp thấp** và bộ chấm chưa được chỉnh theo kết quả |

G6.6 còn yêu cầu dùng model hoặc prompt khác và trả về bản tốt nhất: bài đã dùng prompt riêng, context riêng và trả về bản tốt nhất.

Người chấm đã được cho biết 3 trong 10 điểm đầu chưa khớp quy tắc phát hành (không nói là bài nào); các điểm được giữ nguyên.

Việc còn lại:

1. Viết rõ hơn cách cho điểm, nhất là khi nào một bài chỉ được 1 điểm.
2. Có người thứ hai chấm cùng 30 bài để biết hai người khớp nhau tới đâu.
3. Chỉnh prompt hoặc rubric của bộ chấm theo bộ điểm đó, rồi đo lại.

## Toàn bộ luồng chạy

```mermaid
flowchart TB
    A["Dữ liệu ban đầu<br/>báo cáo T1, S1, P1 của 3 worker, quy tắc phát hành"] --> L
    subgraph OUTER["VÒNG LẶP NGOÀI: review_loop.py, 10 bản phát hành, 6 bản cùng lúc"]
        L["Nhận một bản phát hành"]
    end
    L --> BL["Bộ chấm phân loại từng báo cáo<br/>blocker, warning, ok<br/>khi CHƯA thấy bài viết"]
    BL --> WD["Code suy ra quyết định đúng quy tắc"]
    WD --> W
    subgraph LOOP["VÒNG LẶP TRONG: improve(), tối đa 3 vòng"]
        W["Agent viết: báo cáo + quy tắc<br/>từ vòng 2 thêm bản tốt nhất và nhận xét"] --> CC{"Code kiểm tra:<br/>dạng, độ dài, mã, con số, lỗi chặn?"}
        CC -->|"không đạt"| Z0["0 điểm, không gọi bộ chấm"]
        CC -->|"đạt"| EV["Bộ chấm: prompt và context riêng<br/>không thấy prompt của agent viết"]
        EV --> RD{"Đọc được điểm?"}
        RD -->|"được"| SC["Điểm = quyết định 0,3 + có căn cứ 0,3<br/>+ đủ 0,2 + rõ 0,2"]
        Z0 --> BT{"Cao hơn bản tốt nhất?"}
        SC --> BT
        BT -->|"có, hoặc là bản đầu"| KEEP["Giữ làm bản tốt nhất"]
        KEEP --> TH{"Từ 4,5 điểm?"}
        TH -->|"chưa"| RN{"Đã đủ 3 vòng?"}
        RN -->|"LẶP LẠI: chưa, gửi nhận xét để viết lại"| W
    end
    RD -->|"không, sau 2 lần"| H["Dừng, cần người xem"]
    BT -->|"không tiến bộ"| H
    RN -->|"đủ"| H
    TH -->|"đạt"| P["passed"]
    P --> OUT["Trả về bản TỐT NHẤT, không phải bản cuối"]
    H --> OUT
    OUT ==> RES[("runs/, results.json")]
    KEY[("đáp án ẩn trong cases.py")] -.->|"chỉ dùng sau khi vòng lặp xong"| RES
    RES -->|"LẶP LẠI (ngoài): bản phát hành tiếp theo"| L
    RES -->|"sau 10 bản"| CAL["calibrate.py: so 30 điểm của bộ chấm với người"]
    HUM[("human_ratings.csv: 30 điểm của người")] -.->|"so sánh"| CAL
    style BL fill:#bbdefb,stroke:#1565c0,color:#000
    style EV fill:#bbdefb,stroke:#1565c0,color:#000
    style KEEP fill:#c8e6c9,stroke:#2e7d32,color:#000
    style P fill:#c8e6c9,stroke:#2e7d32,color:#000
    style RES fill:#c8e6c9,stroke:#2e7d32,color:#000
    style Z0 fill:#ffcdd2,stroke:#d32f2f,color:#000
    style H fill:#e1bee7,stroke:#7b1fa2,color:#000
    style HUM fill:#e1bee7,stroke:#7b1fa2,color:#000
    linkStyle 14 stroke:#d32f2f,stroke-width:3px
    linkStyle 23 stroke:#7b1fa2,stroke-width:3px
```

Xanh dương: context riêng của bộ chấm. Xanh lá: được giữ và lưu. Đỏ: viết lại hoặc bị code loại. Tím: cần người, hoặc sang bản phát hành tiếp theo.

## Chạy lại

```bash
pip install -r requirements.txt
python -m pytest -q       # không gọi model
python review_loop.py     # dưới 1 phút, cần OPENROUTER_API_KEY và OPENROUTER_MODEL
python calibrate.py --rate # người chấm từng bài
python calibrate.py       # sau khi đã chấm đủ 30 bài
```

## Giới hạn

- Agent viết và bộ chấm dùng cùng một model, chỉ khác prompt và context, nên có thể cùng mắc một lỗi như ở `coupon`.
- 6 ca đầu đã được dùng để sửa bộ chấm; chỉ 4 ca mới là đánh giá khách quan, và 4 ca là rất ít.
- Quy tắc đã đổi giữa lần chạy đầu và lần chạy sau, nên không so trực tiếp hai lần. Code của bản đầu không được lưu, chỉ có rubric và kết quả.
- Dữ liệu là giả. 30 bài hiệu chuẩn được viết theo ba kiểu có chủ đích để điểm khác nhau.
- Có AI (Claude Code) hỗ trợ.
