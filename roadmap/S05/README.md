# S05 · Skill runtime: tools, scripts & permissions

Skill [`add-eval-case`](add-eval-case/SKILL.md). Thao tác dễ hỏng là **ghi vào bộ đánh giá cố định**, nên chạy bằng
script cố định, agent không tự sửa JSON.

## Bảng quyền

| Quyền | Phạm vi | Dùng để làm gì | Vì sao cần | Mức tự do |
|---|---|---|---|---|
| Đọc file | file trong skill và `evaluation/cases/` | đọc định dạng, xem ca tương tự | không đoán định dạng và id | cao |
| Chạy `check_case.py` | đọc 3 file ca và bản nháp | kiểm bản nháp | kiểm lặp lại được | thấp (lệnh cố định) |
| Chạy `add_case.py` | **ghi đúng một file** `<cases>/<task>.json` | thêm ca đã kiểm | sửa tay dễ làm hỏng JSON hoặc ca cũ | thấp (lệnh cố định) |
| Mạng | **không** | | không cần | |
| Xoá, sửa ca cũ | **không** | | skill chỉ thêm | |

Skill **không khai báo `allowed-tools`**, tức không duyệt trước công cụ nào: host vẫn hỏi người dùng theo cấu hình
quyền của họ khi chạy script.

## Mức tự do theo rủi ro

- **Cao:** chọn nhãn cho ca, đây là việc cần phán đoán.
- **Vừa:** viết bản nháp theo mẫu `assets/draft.json`.
- **Thấp:** kiểm và ghi, chạy đúng script, không biến tấu.

## `add_case.py` bảo vệ thế nào

Kiểm lại bản nháp trước khi ghi, từ chối id đã dùng, giữ nguyên từng byte của các ca cũ, phân tích lại nội dung mới
trước khi thay file, và chỉ nhận 3 tên task nên không ghi được ra file khác.

## Kiểm tra

```powershell
python -m pytest test_s05.py
```

Test chạy script thật trên bản sao các ca đã commit của Mock Project ([fixtures/](fixtures/)).

## Giới hạn

Bảng quyền mô tả cái skill cần; giới hạn thật do host áp đặt. Chưa có người thứ hai duyệt script.

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
