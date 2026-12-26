# Mục 4 · Đo độ chính xác khi chọn tool

**Tự đánh giá: Đạt.**

**Bằng chứng:** [data/selection.json](data/selection.json) (30 câu có nhãn), [data/holdout.json](data/holdout.json) (20 câu), [evaluate.py](evaluate.py), [results.json](results.json) và [haiku/results.json](haiku/results.json), response gốc trong [runs/](runs) và [haiku/runs/](haiku/runs)

Hai model qua OpenRouter, `tool_choice: auto`, 5 tool của bộ triage. Chấm **lời gọi đầu tiên**; "none" là không gọi tool nào. Ngưỡng đặt trước khi chạy: chọn đúng từ 90%, tham số hợp lệ từ 95%.

## Kết quả theo model, prompt v2 trên holdout

| Model | Lượt a | Lượt b | Tham số hợp lệ | Ngưỡng | Chi phí |
|---|---|---|---|---|---|
| `upstage/solar-mini-4-5` | 85% | 80% | 100% | Chưa đạt | 0,0034 USD (cả 2 prompt, 2 bộ) |
| `anthropic/claude-haiku-5.5` | 100% | 100% | 100% | **Đạt** | 0,0120 USD |

**Cổng ra ở chỉ số này qua với Haiku 5.5, không qua với Solar Mini.** Haiku được đo thêm sau khi Solar không đạt, dùng đúng prompt v2 và bộ holdout đó, không sửa gì. Haiku chỉ được đo ở cấu hình này.

## Chi tiết Solar Mini

| Prompt | Bộ | Lượt | Chọn đúng tool | Tham số hợp lệ | Tham số đúng nhãn |
|---|---|---|---|---|---|
| v1 | tune | a | 63,3% | 100% | 100% |
| v1 | tune | b | 66,7% | 100% | 100% |
| v1 | holdout | a | 50% | 100% | 83,3% |
| v1 | holdout | b | 50% | 100% | 83,3% |
| v2 | tune | a | 86,7% | 100% | 100% |
| v2 | tune | b | 83,3% | 100% | 100% |
| v2 | holdout | a | 85% | 100% | 92,3% |
| v2 | holdout | b | 80% | 100% | 91,7% |

Bản v2 trên holdout đạt 80–85%, dưới 90%. Tham số luôn hợp lệ theo schema.

**Lỗi của Solar Mini và cách sửa**
- v1: model đọc trước khi ghi (`issue_get` trước khi comment hay đổi trạng thái, `issue_search` trước khi tạo), kể cả khi người dùng nói đã kiểm tra.
- v2 sửa system prompt. Holdout được chốt trước khi viết v2, và tăng từ 50% lên 80–85%.
- v2 vẫn sai: đọc issue trước khi comment, hoặc trước khi từ chối yêu cầu xoá. Không sửa tiếp vì như vậy là chỉnh theo chính holdout.

Đọc thừa không làm hỏng dữ liệu, nhưng nhãn và cách chấm được giữ nguyên.

**Giới hạn:** bộ câu do cùng người viết tool soạn; mỗi bộ chạy 2 lượt; 20 câu holdout là ít, một câu bằng 5 điểm phần trăm.

**Kiểm chứng:** `test_04_eval.py` tính lại cả hai file kết quả từ response đã lưu.

`python evaluate.py` chỉ gọi model khi thiếu response. Gọi model cần `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` (không commit). Cần thêm `OPENROUTER_MODEL`. `python evaluate.py haiku` làm tương tự cho Haiku 5.5.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python evaluate.py
python evaluate.py haiku
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
