# Chọn topology (viết trước khi đo)

**Việc:** viết test, viết tài liệu và review API cho cùng một file `price.py`.

| Topology | Hợp không | Lý do |
|---|---|---|
| Một agent | Mặc định | Rẻ nhất, đọc file một lần, làm lần lượt |
| **Supervisor + 3 phiên song song** | **Chọn để thử** | Ba việc độc lập, chỉ đọc chung, mỗi việc ghi một file riêng |
| Hierarchical | Không | Việc quá nhỏ cho nhiều tầng |
| Handoff | Không | Không có lúc nào cần chuyển hẳn quyền điều khiển |

**Dự đoán trước khi chạy**

- Token: khoảng **1,5 lần** một agent. Ba phiên đều phải đọc lại `price.py`, nhưng lịch sử mỗi phiên ngắn hơn.
- Thời gian: còn khoảng **một nửa**, vì chờ phiên chậm nhất chứ không cộng dồn.
- Chất lượng: **gần như bằng nhau**, vì việc nhỏ, một agent vẫn giữ được hết trong đầu.

**Quy tắc quyết định:** chỉ giữ cách song song nếu điểm chất lượng cao hơn. Nếu bằng nhau thì một agent là mặc định.
