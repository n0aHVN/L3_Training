# Mục 4 · Kiểm tra schema trước khi dùng output

**Bằng chứng:** [validate.py](validate.py), [triage.schema.json](data/triage.schema.json), [output thật của 4 lượt triage](runs), [report đầu vào](data/triage_holdout.jsonl)

`generate_validated` chỉ trả dữ liệu khi output qua đủ ba lớp: JSON và schema, id khớp với đầu vào, luật nghiệp vụ. Khi lỗi, nó gửi lại prompt kèm đúng thông báo lỗi, tối đa 2 lần, rồi ném `OutputRejected`. Không có đường nào đưa output chưa kiểm tra xuống bước sau.

**Kiểm chứng:** `test_04_validation.py` dùng model giả để thử JSON hỏng, JSON bị cắt, giá trị sai, thiếu report và trường hợp hết lượt. Test cũng cho output thật đi qua đủ ba lớp: cả 4 lượt triage hợp lệ schema và luật nghiệp vụ 100% ngay lần đầu, nên vòng gửi lại mới chỉ được thử bằng model giả.

## Output trong `runs/` được tạo thế nào

AI agent trong Grok Build soạn và chạy theo yêu cầu của n0aHVN. Prompt, dữ liệu, đáp án và test được chốt trước khi chạy model. Mỗi lượt là một subagent Claude Sonnet 5.6, effort low: nó đọc `prompt.txt` và ghi `output.txt`, và transcript cho thấy không lượt nào mở file khác.

Giới hạn: dữ liệu giả tự soạn, bộ nhỏ, mỗi lượt gộp cả bộ vào một prompt. Subagent có system prompt riêng của Grok Build, nên kết quả có thể khác khi gọi API trực tiếp.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```
