# Mục 7 · Structured output và strict tool schema

**Tự đánh giá: Một phần.** Request đã dựng xong nhưng chưa được gửi tới API thật, vì chưa có API key.

**Bằng chứng:** [request.py](request.py), [triage.schema.json](../data/triage.schema.json), [g1/validate.py](../g1/validate.py)

- `structured_output_request` dùng `output_config.format` với JSON schema.
- `strict_tool_request` dùng tool có `strict: true` với cùng schema.
- Schema đóng (`additionalProperties: false`), mọi trường bắt buộc, có lối thoát `cannot_extract`.
- Code vẫn kiểm tra khoảng của `confidence`, trích dẫn có thật trong report, security không được là S3, và đẩy S1 hoặc độ tin cậy dưới 0,7 cho người duyệt.

**Đã thấy trên output thật:** report h06 ("pls help it is broken again!!!") được trả `cannot_extract` ở các lượt triage. Các lượt đó lấy JSON theo chỉ dẫn trong prompt, không qua structured output của API.

**Để lên Đạt:** gửi request bằng API key, lưu response và chạy qua `validate_batch`.

**Kiểm chứng:** `test_07_structured.py`.
