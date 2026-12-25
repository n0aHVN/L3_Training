# Mục 2 · Nạp theo ba tầng và kích thước SKILL.md (S02)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [agent.py](agent.py) (host), [trace_skill.py](trace_skill.py), [SKILL.md](bug-report-triage/SKILL.md), [catalog/](catalog) (3 skill khác cùng cài)

| Tầng | Vào context khi nào | Nội dung |
|---|---|---|
| 1 | Luôn luôn | `name` và `description` của cả 4 skill |
| 2 | Khi model gọi `load_skill` | Thân `SKILL.md` |
| 3 | Khi model gọi `read_file` hoặc `run_script` | File trong `references/`, hoặc **chỉ output** của script |

**Kích thước:** `SKILL.md` dưới 500 dòng và dưới khoảng 5.000 token. Ngưỡng này lấy từ đặc tả Agent Skills, không có trong roadmap.

**Kiểm chứng:** `test_02_loading.py` dùng model giả: nội dung tầng 2 và 3 không có trong context trước khi được gọi, mã nguồn script không bao giờ vào context, host từ chối file ngoài skill và dừng ở trần lượt.

## Trace thật

Model: `upstage/solar-mini-4-5` qua OpenRouter, ngày 26/12/2026, không bật reasoning. File: [traces/triage.json](traces/triage.json), [traces/unrelated.json](traces/unrelated.json).

**Đề bài triage hai report:**

| Lượt | Tầng | Vào context | Ký tự | Token vào của lượt kế tiếp |
|---|---|---|---|---|
| 0 | 1 | Tên và mô tả của 4 skill | 1182 | 795 |
| 1 | 2 | Thân `SKILL.md` | 2063 | 1354 |
| 2 | 3 | `references/conventions.md` | 1042 | 1673 |
| 3 | 3 | Output của `validate_records.py` (`OK`) | 2 | 1901 |

Mã nguồn script dài 3109 ký tự nhưng không vào context, chỉ output vào.

**Đề bài không liên quan** ("load testing là gì"): chỉ có tầng 1, không skill nào được nạp.

`SKILL.md` hiện có 59 dòng, thân 2063 ký tự.

`python trace_skill.py` chỉ gọi model khi chưa có trace đã lưu; xoá `traces/` để chạy lại. Gọi model cần `OPENROUTER_MODEL` và `OPENROUTER_API_KEY` trong biến môi trường hoặc file `.env` (không commit).

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
python trace_skill.py
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
