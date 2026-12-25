# Mục 9 · Chọn effort theo route

**Tự đánh giá: Một phần.** Mới chạy effort low, nên chưa có sweep để so sánh.

**Bằng chứng:** [sla_credit.v1.j2](../prompts/sla_credit.v1.j2), [kết quả](../runs/results.json)

| Route | Low | Medium | High | Ngưỡng tự đặt | Chọn tạm |
|---|---|---|---|---|---|
| `triage` v2 | 91,7% và 100% | chưa đo | chưa đo | 90% | low |
| `policy_qa` v2 | 91,7% | chưa đo | chưa đo | 90% | low |
| `sla_credit` v1 | không có output | chưa đo | chưa đo | 100% | chưa chọn |

Hai route đầu đã qua ngưỡng ở mức effort thấp nhất.

Lượt `sla_credit` bị nhà cung cấp model chặn theo chính sách sử dụng. Không thử lại với câu chữ khác, theo quy tắc xử lý refusal trong roadmap. Độ chính xác của route này chưa được đo.

**Tagged reasoning:** chỉ `sla_credit` yêu cầu `<thinking>` và `<answer>`, vì kế toán cần dấu vết khi khách khiếu nại số tiền. `triage` và `policy_qa` không dùng. `parse_tagged` tách dấu vết khỏi đáp số để code chỉ dùng đáp số.

**Để lên Đạt:** chạy cùng bộ dữ liệu ở medium và high, đo thêm token và độ trễ, và có kết quả cho `sla_credit`.

**Kiểm chứng:** `test_09_trace.py`.
