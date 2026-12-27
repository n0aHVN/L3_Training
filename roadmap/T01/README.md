# T01 · Tool schemas

Ba tool đọc thư và lịch cho Mock Project (DuetMini). Model đề xuất tool và tham số, host kiểm tra theo JSON Schema rồi mới chạy.

Dữ liệu là giả, mô phỏng Gmail và Calendar mà Mock Project đọc. Bài này không sửa và không chép mã của DuetMini.

## Bằng chứng theo đề

| Đề yêu cầu | Ở đâu |
|---|---|
| Code định nghĩa tool | [tools.py](tools.py) (dữ liệu: [store.py](store.py)) |
| Log một lần gọi đúng | [runs/model-success.json](runs/model-success.json) |
| Log một lần trả lỗi, model sửa được | [runs/model-error.json](runs/model-error.json) |
| Lỗi validate theo schema, không qua model | [runs/direct.json](runs/direct.json) |

## Tool

| Tool | Tham số | Dùng khi |
|---|---|---|
| `search_emails` | `query` (1–100 ký tự), `limit` (1–10) | Chưa có id |
| `get_email` | `id` dạng `gmail:...` | Đã có id |
| `list_events` | `date` dạng `YYYY-MM-DD` | Xem lịch một ngày |

Schema đặt `additionalProperties: false`. Lỗi trả về `is_error: true` kèm lý do và việc nên làm tiếp. Vòng lặp chủ ([loop.py](loop.py)) giới hạn 8 lượt và từ chối lời gọi giống hệt lần thứ ba.

## Kết quả chạy thật (`anthropic/claude-haiku-5.5` qua OpenRouter)

- **Gọi đúng:** "Lan đổi giờ buổi Alpha review thành mấy giờ?" → `search_emails` (2 lần) → `get_email gmail:a1` → trả lời 10:30 ngày 28/12.
- **Gọi lỗi:** yêu cầu mở `gmail:zz9` → `is_error: true`, "No email has the id gmail:zz9. Call search_emails to get real ids." → model chuyển sang `search_emails`, rồi `get_email gmail:a4`.

## Độ chính xác chọn tool (cổng ra module)

20 yêu cầu có nhãn ([cases.json](cases.json)), mỗi câu chạy 2 lần, chỉ chấm câu trả lời đầu. Ngưỡng 90% do mình đặt trước khi chạy.

| Chỉ số | Kết quả |
|---|---|
| Chọn đúng tool (hoặc không gọi) | 97,5% |
| Tham số hợp lệ theo schema | 100% |
| Đúng cả giá trị đã gán nhãn | 97,5% |

Một lượt trượt: `c01-a`. Số liệu: [results.json](results.json), câu trả lời lưu ở [runs/eval](runs/eval).

## Chạy lại

```powershell
pip install -r requirements.txt
```

```powershell
python -m pytest -q
```

Test không gọi model. `python log_calls.py` và `python eval_selection.py` chỉ gọi model cho phần chưa có trong `runs/` và cần `OPENROUTER_API_KEY`.

## Giới hạn

- Định dạng chat completions không có trường `is_error`, nên cờ được ghi vào nội dung (`is_error: true. ...`). File log ghi theo khối `tool_use` / `tool_result`.
- Model được gọi qua OpenRouter, không gọi thẳng API của Anthropic.
- Bộ 20 câu nhỏ, do người viết tool (có AI hỗ trợ) soạn và chưa có người thứ hai duyệt nhãn.
