# Mục 7 · Structured output và strict tool schema

**Tự đánh giá: Đạt.** Hai request đã gửi qua OpenRouter tới `upstage/solar-mini-4-5`, cả hai output đều đúng schema và qua luật nghiệp vụ.

**Bằng chứng:** [request.py](request.py), [send.py](send.py), [api.py](api.py), [triage.v2.j2](prompts/triage.v2.j2), [triage.schema.json](data/triage.schema.json), [report đầu vào](data/triage_holdout.jsonl), [validate.py](validate.py), [responses/](responses) (response gốc, [results.json](responses/results.json), [log lượt gọi](responses/calls.jsonl))

- `structured_output_request` dùng `response_format` kiểu `json_schema`, `strict: true`.
- `strict_tool_request` dùng tool có `strict: true` với cùng schema và ép gọi đúng tool đó.
- Cả hai đặt `provider.require_parameters` để không bị định tuyến tới nhà cung cấp bỏ qua tham số.
- Schema đóng (`additionalProperties: false`), mọi trường bắt buộc, có lối thoát `cannot_extract`.
- Code vẫn kiểm tra khoảng của `confidence`, trích dẫn có thật trong report, security không được là S3, và đẩy S1 hoặc độ tin cậy dưới 0,7 cho người duyệt.

| Request | `finish_reason` | Record được nhận | `cannot_extract` | Chờ người duyệt | Token vào / ra | Thời gian |
|---|---|---|---|---|---|---|
| Structured output | `stop` | 12/12 | h06 | 5 | 1763 / 717 | 1,8 s |
| Strict tool | `tool_calls` | 12/12 | h06 | 5 | 1943 / 789 | 1,8 s |

**Đã sửa sau khi xem output:** lượt strict tool đầu để `tool_choice: "auto"`, model trả JSON dạng chữ thay vì gọi tool nên code không nhận ([response](responses/strict_tool.auto.json)). Sau đó request được đổi sang ép gọi `record_triage` và gửi lại một lần. Log có ba dòng vì lý do này.

**Giới hạn:**

- Mỗi kiểu chỉ có một lượt được nhận.
- Từ response không xác định được nhà cung cấp có ép schema khi sinh output hay chỉ coi là gợi ý. Vì vậy code vẫn kiểm tra lại schema.
- "Đúng schema và luật nghiệp vụ" không có nghĩa là phân loại đúng so với đáp án.
- Model này khác model của các lượt ở mục 1 đến 6 và 8, nên không so số giữa hai nhóm.
- Lượt đầu với `nvidia/nemotron-3.5-super-vl:free` được giữ ở [nemotron/](nemotron).

**Kiểm chứng:** `test_07_structured.py`, `test_07_send.py`.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python send.py
```

`send.py` chấm lại response đã lưu mà không gọi model; xoá file response để gửi lại. Gọi model mới cần `OPENROUTER_MODEL` và `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` (không commit).
