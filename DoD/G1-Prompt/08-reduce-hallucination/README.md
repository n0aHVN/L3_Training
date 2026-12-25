# Mục 8 · Giảm hallucination theo lớp

**Bằng chứng:** [policy_qa.v2.j2](../prompts/policy_qa.v2.j2), [bộ câu hỏi](../data/policy_qa.json), [kết quả](../runs/results.json)

**Các lớp trong v2:** chỉ trả lời từ tài liệu → trích nguyên văn trước → `insufficient_evidence` khi không có bằng chứng → sửa giả định sai trong câu hỏi → code gỡ câu trả lời có trích dẫn không khớp tài liệu.

12 câu hỏi, trong đó 4 câu tài liệu không có đáp án và 1 câu cài giả định sai.

| Prompt | Accuracy | Abstention rate (đúng ra 33,3%) | Từ chối đúng | Từ chối nhầm | Bị verifier gỡ |
|---|---|---|---|---|---|
| v1, không có lớp nào | 100% | 33,3% | 4/4 | 0 | 0 |
| v2, đủ các lớp | 91,7% | 25% | 3/4 | 0 | 0 |

**Đọc kết quả:** trên bộ dễ này v1 không bịa câu nào, nên v2 không có gì để giảm và **không** chứng minh được mức cải thiện. V2 mất điểm ở q12 (đổi hoàn tiền thành store credit): nó nói đúng rằng chính sách không nhắc đến, nhưng gắn status `answered` thay vì `insufficient_evidence`. Theo dõi abstention rate cạnh accuracy đã làm lộ điểm này.

Lợi ích đo được của v2 là mọi câu trả lời đều có trích dẫn mà code kiểm tra được. Abstention của v1 phải đoán bằng regex, còn v2 có trường `status`.

**Bước tiếp:** thêm câu hỏi khó và tài liệu gần giống nhau; làm rõ trong prompt rằng "chính sách không nhắc đến" là `insufficient_evidence`.

**Kiểm chứng:** `test_08_verifier.py`.
