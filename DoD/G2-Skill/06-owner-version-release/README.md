# Mục 6 · Owner, version, changelog và đánh giá phát hành (S07)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [SKILL.md](bug-report-triage/SKILL.md) (`metadata.owner`, `metadata.version`), [CHANGELOG.md](bug-report-triage/CHANGELOG.md)

| | |
|---|---|
| Owner | n0aHVN |
| Version | 1.0.0 (semantic versioning) |
| Nơi phân phối | Sao chép thư mục vào `.claude/skills/` của repo, đổi qua pull request |
| Điều kiện phát hành | Precision và recall từ 0,9, outcome hơn baseline |
| Ngừng dùng | Bản cũ được ghi "deprecated" trong changelog khi bản mới qua đánh giá, và gỡ sau 30 ngày |

## Đánh giá của bản 1.0.0

[release-1.0.0.json](release-1.0.0.json), model `upstage/solar-mini-4-5` qua OpenRouter, ngày 26/12/2026, không bật reasoning.

| Chỉ số | Kết quả | Điều kiện phát hành |
|---|---|---|
| Trigger precision / recall (24 prompt) | 1 / 0,917 | từ 0,9 |
| Đúng cả 3 trường, có skill | 100% | hơn baseline |
| Đúng cả 3 trường, không skill | 8,3% | |

Đánh giá chạy lại được ngay trong thư mục này: [evaluate.py](evaluate.py), [data/](data), [runs/](runs). `test_06_published.py` tính lại file release từ response đã lưu.

**Giới hạn:** bộ đánh giá nhỏ, và prompt trigger do cùng người viết `description` soạn. Người review độc lập chưa ký duyệt.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
