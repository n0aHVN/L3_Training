# Mục 6 · Chỉ dẫn rõ ràng, có lý do

**Bằng chứng:** [triage.v2.j2](prompts/triage.v2.j2), [policy_qa.v2.j2](prompts/policy_qa.v2.j2), [sla_credit.v1.j2](prompts/sla_credit.v1.j2)

| Yêu cầu | `triage` | `policy_qa` |
|---|---|---|
| Người đọc | QA lead trực, xem trên điện thoại | Nhân viên hỗ trợ, dán vào chat |
| Mục đích | Bản ghi để script nạp vào tracker | Câu trả lời kiểm tra được trong vài giây |
| Độ dài | Trích dẫn tối đa 20 từ | Trả lời tối đa 30 từ |
| Thiếu dữ liệu | `cannot_extract` và null | `insufficient_evidence` và null |
| Lý do | Mỗi luật có "because" | Mỗi luật có "because" |

**Kiểm chứng:** `test_06_lint.py` kiểm tra người đọc, mục đích, giá trị khi thiếu dữ liệu, lý do của từng luật và không có từ viết hoa kiểu quát. Linter đã bắt được một luật thiếu lý do trong `triage`, và luật đó được sửa trước khi chạy model. Giới hạn độ dài được rà bằng mắt, không có test.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```
