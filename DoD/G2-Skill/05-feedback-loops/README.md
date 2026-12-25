# Mục 5 · Workflow mặc định và vòng lặp có trần (S06)

**Tự đánh giá: Đạt.**

**Bằng chứng:** [SKILL.md](bug-report-triage/SKILL.md) (mục Workflow và Validation loop), [validate_records.py](bug-report-triage/scripts/validate_records.py)

- **Một workflow mặc định** 5 bước dạng checklist: đọc quy ước, soạn, kiểm tra, sửa, trả lời.
- **Vòng kiểm tra → sửa → kiểm tra:** tối đa 3 vòng, sau đó dừng và báo lỗi còn lại, ghi rõ bản ghi nào chưa hợp lệ.
- **Script không chạy được:** thử thêm tối đa 2 lần với input khác, không sửa script.
- **Thiếu input:** hỏi, không bịa report, id hay component.
- Lỗi của script nêu rõ trường và giá trị được phép, nên sửa được.

**Lượt chạy thật:** [runs/with_skill-a.json](runs/with_skill-a.json). Model đi đúng workflow: nạp skill, đọc quy ước, chạy script, được `OK` rồi mới trả lời. Vì output đúng ngay lần đầu, nhánh sửa lỗi **chưa được model thật đi qua**; nó chỉ được kiểm bằng test.

**Kiểm chứng:** `test_05_loop.py` kiểm tra checklist, trần của cả hai vòng, và một lượt lỗi → sửa → `OK`. `test_05_real_run.py` kiểm tra lượt chạy thật.

## Chạy lại

Trong thư mục này:

```bash
pip install -r requirements.txt
python -m pytest -q
```

Bài làm có AI agent (Claude Code) hỗ trợ theo yêu cầu của n0aHVN.
