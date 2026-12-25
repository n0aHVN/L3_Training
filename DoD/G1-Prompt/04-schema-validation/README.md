# Mục 4 · Kiểm tra schema trước khi dùng output

**Bằng chứng:** [g1/validate.py](../g1/validate.py), [triage.schema.json](../data/triage.schema.json)

`generate_validated` chỉ trả dữ liệu khi output qua đủ ba lớp: JSON và schema, id khớp với đầu vào, luật nghiệp vụ. Khi lỗi, nó gửi lại prompt kèm đúng thông báo lỗi, tối đa 2 lần, rồi ném `OutputRejected`. Không có đường nào đưa output chưa kiểm tra xuống bước sau.

**Kiểm chứng:** `test_04_validation.py` dùng model giả để thử JSON hỏng, JSON bị cắt, giá trị sai, thiếu report và trường hợp hết lượt. Với output thật, cả 4 lượt triage hợp lệ schema và luật nghiệp vụ 100% ngay lần đầu, nên vòng gửi lại mới chỉ được thử bằng model giả.
