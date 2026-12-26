# Rà soát script và thư viện đi kèm

Người rà: AI (Claude Code), tự rà. **Chưa có đồng đội hay mentor duyệt.**

| Mục | Kết quả |
|---|---|
| Thư viện bên thứ ba của skill | Không có, chỉ dùng thư viện chuẩn (`argparse`, `json`, `os`, `pathlib`, `re`, `sys`) |
| Mạng | Không script nào mở kết nối |
| Tiến trình con, `eval`, `exec` | Không có |
| Ghi file | Chỉ `add_case.py`: ghi file tạm rồi thay `<cases>/<task>.json`; `task` chỉ nhận 3 giá trị cố định |
| Dữ liệu vào | Bản nháp là JSON, được kiểm trước khi dùng; không chạy nội dung của bản nháp |
| Chạy lại nhiều lần | Id đã dùng bị từ chối, nên không thêm trùng |

Điểm còn yếu:

- `--cases` cho phép chỉ sang thư mục khác có đủ ba file. Quyền chạy lệnh của host là thứ giới hạn điều này.
- Hai lần chạy `add_case.py` cùng lúc trên một file có thể làm mất một ca. Skill thiết kế cho một người dùng.
- Luật trong `case_rules.py` là bản chuyển tay từ Java. Nếu bộ nạp đổi, bản này không tự đổi theo.
- `agent.py` (host thử nghiệm, không thuộc skill) chạy script bằng `subprocess` trong một bản sao dự án tạm.
