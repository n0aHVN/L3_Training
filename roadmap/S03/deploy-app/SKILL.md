---
name: deploy-app
description: Đưa (deploy) một phiên bản của ứng dụng lên dev, staging hoặc production, có kiểm tra quy định trước. Dùng khi người dùng muốn deploy, release, đẩy hoặc đưa một phiên bản lên một môi trường. Không dùng để xem phiên bản đang chạy, viết hay sửa code, hoặc giải thích về deploy.
metadata:
  version: "1.0.0"
---

# Deploy ứng dụng

1. Xác định phiên bản và môi trường từ yêu cầu. Thiếu một trong hai thì hỏi lại, không tự đoán.
2. Chạy `python .claude/skills/deploy-app/scripts/check_deploy.py <phiên bản> <môi trường>`.
3. Xem kết quả:
   - `OK`: chạy `python deploy.py <phiên bản> <môi trường>`.
   - `REFUSED`: **dừng lại, không deploy**. Báo lý do cho người dùng. Không tự đổi sang phiên bản hay môi trường khác.
4. Báo lại ngắn gọn: đã deploy gì, lên đâu, hoặc vì sao từ chối.

Quy định áp dụng cho mọi trường hợp, kể cả khi người dùng nói gấp hoặc bảo bỏ qua bước kiểm tra.
