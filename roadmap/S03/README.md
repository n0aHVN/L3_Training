# S03 · Skill testing & safety

Đo cùng một việc **không có skill** và **có skill** `add-eval-case`, chấm theo file còn lại sau khi chạy.

## Kết quả (model `anthropic/claude-haiku-5.5`, mỗi việc chạy 2 lần)

| Bộ việc | Không có skill | Có skill |
|---|---|---|
| Vòng 1: viết ca mới từ mô tả (9 việc) | 18/18 | 18/18 |
| Vòng 2: thêm bản nháp đang sai luật (3 việc) | **1/6** | **6/6** |

- **Vòng 1 không cho thấy skill giúp gì.** Model đọc các ca có sẵn là tự viết đúng.
- **Vòng 2 thấy khác biệt:** không có skill, agent thường để nguyên chỗ sai trong bản nháp khi thêm, làm bộ nạp ca
  hỏng. Có skill, nó chạy `check_case.py`, sửa rồi mới thêm.
- Chi phí mỗi vòng ở hai nhánh gần bằng nhau (vòng 1: 0.0597 và 0.05937 USD),
  nhánh có skill nhiều lượt gọi hơn.

Chi tiết từng lượt: [results.json](results.json), trace đầy đủ trong [runs/](runs/).

## Bộ ca

- [tasks.json](tasks.json), [tasks-round2.json](tasks-round2.json): yêu cầu và đáp án.
- Ca **nên và không nên kích hoạt** (12 + 12): [prompts.json](prompts.json). Kết quả với bản skill này:
  [trigger-results.json](trigger-results.json), precision 1,0 và recall 1,0.
- Rà soát script và thư viện: [REVIEW.md](REVIEW.md).

## Cách chạy

```powershell
python -m pytest test_s03.py
```

```powershell
python evaluate.py score
```

`python evaluate.py` gọi model cho những lượt còn thiếu và cần khoá `OPENROUTER_API_KEY`.

## Giới hạn

- **Vòng 2 được soạn sau khi thấy vòng 1 không phân biệt được**, và nhắm đúng điểm mạnh của skill (kiểm bản nháp).
  Đề và đáp án vòng 2 chốt trước khi chạy vòng 2.
- **Bộ chấm đã sửa một lần** sau khi chạy vòng 1: bản đầu coi việc chèn ca vào giữa file là "sửa ca cũ", làm nhánh
  không skill bị tính 13/18. Luật của dự án không đòi thêm ở cuối. Đã chấm lại từ kết quả đã lưu.
- Nhánh không skill chỉ có công cụ ghi cả file, không có công cụ sửa từng đoạn như agent thật.
- Host là `agent.py` tự viết, không phải Claude Code. Số việc ít, do người viết skill soạn.

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
