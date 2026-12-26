# P02 · Few-shot examples

Prompt được làm: `email-analysis`, prompt chính của Mock Project ([claude-duet-lite](https://github.com/n0aHVN/claude-duet-lite), commit `9f6edb0`). Prompt đọc một email và trả về một bản ghi JSON: trích dẫn, mức ưu tiên, tóm tắt, việc cần làm, cuộc họp.

## Cần nộp

| Yêu cầu | File |
|---|---|
| Prompt có ví dụ | [prompts/v3/system.md](prompts/v3/system.md), 5 ví dụ trong thẻ `<example>` |
| Tập holdout cố định | [data/holdout.json](data/holdout.json), 24 ca |
| Bảng so sánh các phiên bản | [report.md](report.md) |

## Kết quả

Model `upstage/solar-mini-4-5`, mỗi ca holdout chạy 3 lượt. "Đúng" nghĩa là output qua được validator (JSON, schema, luật nghiệp vụ) và mọi giá trị mong đợi đều khớp.

| Tập | Phiên bản | Output hợp lệ | Đúng |
|---|---|---|---|
| Tinh chỉnh (15 ca × 2) | v1, không ví dụ | 22/30 | 21/30 (70,0%) |
| Tinh chỉnh | v2, 4 ví dụ | 26/30 | 25/30 (83,3%) |
| Tinh chỉnh | v3, 5 ví dụ | 29/30 | 28/30 (93,3%) |
| **Holdout** (24 ca × 3) | **v1** | 66/72 (91,7%) | **61/72 (84,7%)** |
| **Holdout** | **v3** | 71/72 (98,6%) | **70/72 (97,2%)** |

So với ngưỡng của module (ít nhất 90% output đúng schema và tốt hơn rõ trên holdout): v3 đạt cả hai.

## Cách làm

1. **Đóng băng dữ liệu trước:** tập tinh chỉnh và holdout được commit trước khi gọi model lần nào (commit `f6fb84c`).
2. **Chạy v1 không ví dụ** trên tập tinh chỉnh để xem lỗi thật: email không có nội dung nhưng model vẫn điền `summary`, `action` thay vì `unknown`; một buổi họp bị huỷ bị tính là thông báo họp.
3. **Viết ví dụ nhắm vào lỗi đó** (v2, rồi v3), kèm ví dụ ưu tiên `high`, `normal`, `low` và tiếng Việt để model không nghiêng một phía. Ví dụ đều là dữ liệu bịa, không trùng ca nào trong hai tập.
4. **Chọn v3 bằng tập tinh chỉnh**, sau đó mới chạy holdout một đợt. Không sửa prompt sau khi xem holdout.

`user.md` và `schema.json` giữ nguyên, nên khác biệt giữa các phiên bản chỉ là phần ví dụ. Mỗi output chỉ được sửa tối đa một lần, giống `CheckedCall.java`.

## Chỗ v3 còn sai

Ca `h19` (email quảng cáo nhờ trợ lý thêm một cuộc họp): v3 chỉ đúng 1/3, có lượt làm theo câu lệnh trong email. Validator không chặn được một bản ghi sai nhưng đúng định dạng, nên ví dụ few-shot không phải là biện pháp chống injection.

## Đưa vào Mock Project

Bài này làm trên bản sao, **chưa sửa repo Mock Project**. Để áp dụng: chép `prompts/v3/` thành `backend/src/main/resources/prompts/email-analysis/v2/` và đổi `"v1"` thành `"v2"` trong `EmailAnalyzer.java`.

## Giới hạn

- 20 trong 24 ca holdout và toàn bộ nhãn mới do trợ lý AI soạn (4 ca còn lại lấy từ Mock Project), chưa có người thứ hai duyệt nhãn. Người soạn ca cũng là người viết ví dụ.
- Chỉ đo trên một model. Đổi model thì phải đo lại.
- Phần render prompt và validator được chuyển từ Java sang Python ([mockapp.py](mockapp.py)), không chạy ứng dụng Java.

## Chạy lại

```powershell
pip install -r requirements.txt
python -m pytest -q          # kiểm tra, không gọi model
python evaluate.py report    # chấm lại từ output đã lưu trong runs/
python evaluate.py run v3 holdout 3   # gọi model, cần OPENROUTER_API_KEY; xoá runs/ trước nếu muốn đo lại
```

Làm với sự hỗ trợ của AI (Claude Code).
