# Mục 9 · Chọn effort theo route

**Tự đánh giá: Một phần.** Đã sweep 3 route × 3 effort × 2 lượt trên bộ đánh giá có sẵn và chọn effort cho từng route. Còn thiếu: số đo chưa cho thấy các mức effort làm model suy nghĩ khác nhau rõ ràng. Để đạt cần so các mức cách xa nhau hơn (`none`, `max`) hoặc dùng bộ đánh giá khó hơn.

**Bằng chứng:** [sweep.py](sweep.py), [results.json](results.json), [log lượt gọi](calls.jsonl), prompt, output và response gốc trong [runs/](runs) (các thư mục `api-*`), [prompts/](prompts), [bộ đánh giá](data), [code chấm](score.py)

Model: `upstage/solar-mini-4-5` qua OpenRouter, ngày 25/12/2026. Model này khai báo hỗ trợ các mức low, medium, high.

## Kết quả

Mỗi ô là 2 lượt. Token reasoning ghi theo từng lượt, các cột còn lại là trung bình.

| Route | Effort | Độ chính xác | Token reasoning | Token ra | Thời gian | Chi phí |
|---|---|---|---|---|---|---|
| `triage` v2 | low | 100%, 100% | 4096 / 4096 | 4823 | 9,7 s | $0,00061 |
| `triage` v2 | medium | 100%, 100% | 6390 / 1635 | 4662 | 10,4 s | $0,00057 |
| `triage` v2 | high | 100%, 100% | 4852 / 5938 | 5967 | 15,2 s | $0,00073 |
| `policy_qa` v2 | low | 100%, 100% | 4096 / 2166 | 3655 | 6,9 s | $0,00045 |
| `policy_qa` v2 | medium | 100%, 100% | 3767 / 2092 | 3453 | 6,6 s | $0,00044 |
| `policy_qa` v2 | high | 100%, 100% | 2185 / 3744 | 3489 | 6,4 s | $0,00044 |
| `sla_credit` v1 | low | 100%, 100% | 2840 / 2089 | 3376 | 5,4 s | $0,00042 |
| `sla_credit` v1 | medium | 100%, 100% | 2157 / 2500 | 3210 | 4,7 s | $0,00040 |
| `sla_credit` v1 | high | 100%, 100% | 3036 / 3514 | 4353 | 6,4 s | $0,00053 |

## Chọn effort

| Route | Ngưỡng tự đặt | Chọn | Lý do |
|---|---|---|---|
| `triage` | 90% | low | Đạt 100%; high tốn thêm token và thời gian mà không tăng độ chính xác |
| `policy_qa` | 90% | low | Đạt 100%; medium và high không tốt hơn |
| `sla_credit` | 100% | low | Đạt 100% cả 2 lượt, có dấu vết ở 6/6 case |

**Tagged reasoning:** chỉ `sla_credit` yêu cầu `<thinking>` và `<answer>`, vì kế toán cần dấu vết khi khách khiếu nại số tiền. `triage` và `policy_qa` không dùng. `parse_tagged` tách dấu vết khỏi đáp số để code chỉ dùng đáp số.

## Giới hạn

- **Mức effort khác nhau yếu:** trung bình token reasoning là low 3230, medium 3090, high 3878. Dao động giữa hai lượt cùng mức còn lớn hơn chênh lệch giữa các mức.
- Ba lượt low dừng đúng ở 4096 token reasoning. Có vẻ low đặt trần ở đó, nhưng đây là suy đoán từ số đo, chưa thấy tài liệu nói vậy.
- **Bộ đánh giá quá dễ cho model này:** mọi lượt đều 100%, nên không phân biệt được chất lượng giữa các mức.
- Chưa đo trường hợp tắt reasoning, có thể còn rẻ hơn low.
- Bộ dữ liệu nhỏ và mỗi ô chỉ 2 lượt.

## Các lượt trước

- Sweep đầu dùng `nvidia/nemotron-3.5-super-vl:free`, giữ ở [nemotron/](nemotron). Sweep dừng ở 17/18 lượt khi đổi model. Token reasoning không tăng theo effort.
- Lượt `sla_credit` chạy bằng Claude trước đó bị nhà cung cấp chặn ([prompt](runs/sla-v1/prompt.txt), không có output) và được giữ nguyên là chưa đo. Sweep này dùng nhà cung cấp khác, câu chữ prompt không đổi.

**Kiểm chứng:** `test_09_trace.py`, `test_09_sweep.py`.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python sweep.py
```

`sweep.py` chấm lại response đã lưu mà không gọi model. Gọi model mới cần `OPENROUTER_MODEL` và `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` (không commit).
