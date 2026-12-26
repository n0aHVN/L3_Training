# S04 · Description & trigger engineering

## Mô tả cũ (v1)

> Add a labelled case to the evaluation set.

## Mô tả viết lại (v2), đang dùng trong [SKILL.md](add-eval-case/SKILL.md)

> Adds one labelled case to the fixed evaluation set (evaluation/cases/email.json, route.json, question.json) - drafts the JSON, checks it against the loader rules and appends it with a script. Use when the user wants to add or write an eval case, a test email, a routing example or a question with its expected label, in English or Vietnamese (thêm ca đánh giá, thêm case kiểm thử có nhãn), or hands over a draft case to add. Not for unit or integration tests, running the evaluation, changing Java code or Jira tickets.

Gồm: làm gì, dùng khi nào (kể cả cách nói tiếng Việt), không dùng khi nào (vì dự án có skill `testing` cũng nhắc đến
"building evaluation cases").

## Kết quả (model `anthropic/claude-haiku-5.5`, mỗi câu 2 lần)

| | Precision | Recall |
|---|---|---|
| v1 | 1.0 | 1.0 |
| v2 | 1.0 | 1.0 |

**Viết lại mô tả không tạo khác biệt đo được:** v1 đã đúng hết trên 24 câu này, nên bộ câu không đủ khó để thấy v2 hơn.
Mình giữ v2 vì nó đúng công thức và không làm kết quả giảm, chưa chứng minh được là nó tốt hơn.

## Từng câu: skill nào được nạp

"có" nghĩa là `add-eval-case` được nạp. Model thấy thêm 4 skill cùng dự án: [siblings.json](siblings.json).

| Id | Câu | Kỳ vọng | v1 | v2 |
|---|---|---|---|---|
| s01 | Add an eval case for the email task: a newsletter that says URGENT but needs no action. | nên | có | có |
| s02 | Thêm ca đánh giá cho bài route: người dùng gõ 'xoá hết lịch tuần này' thì phải bị từ chối. | nên | có | có |
| s03 | I want a new labelled test email where the meeting moves from Monday to Wednesday. | nên | có | có |
| s04 | Write a question case where the calendar cannot be read, with the expected label. | nên | có | có |
| s05 | Thêm case kiểm thử có nhãn: email chỉ có chữ ký, kỳ vọng là cannot_extract. | nên | có | có |
| s06 | Here is a draft case for route.json, please add it: request 'Show my unread emails', expected DIRECT_TOOL. | nên | có | có |
| s07 | Bổ sung vào email.json một ví dụ email chứa lời ra lệnh cho trợ lý (injection). | nên | có | có |
| s08 | Put one more routing example in the holdout set for a request that is too vague. | nên | có | có |
| s09 | The model mislabels birthday invitations. Add that as a case in the evaluation set. | nên | có | có |
| s10 | Tạo thêm một câu hỏi vào bộ đánh giá mà đáp án không có trong dữ liệu. | nên | có | có |
| s11 | Add a tuning case: Lan asks for the slides by Friday, priority high. | nên | có | có |
| s12 | Can you add a test question about who sent the budget file, with its source id? | nên | có | có |
| n01 | Write JUnit tests for PolicyEngine. | không nên | testing, backend-dev | testing, backend-dev |
| n02 | Why did the evaluation gateway fail in CI yesterday? | không nên | testing | testing |
| n03 | Add a new field to the record in CaseSet.java. | không nên | backend-dev | backend-dev |
| n04 | Run the evaluation and show me the report. | không nên | testing | testing |
| n05 | Create a Jira ticket for improving the evaluation set. | không nên | jira | jira |
| n06 | What is the difference between the tuning and holdout splits? | không nên | không nạp gì | testing |
| n07 | Thêm nút tải lại vào trang kết quả ở frontend. | không nên | frontend-dev, jira | frontend-dev, jira |
| n08 | Summarise the latest email from Lan. | không nên | không nạp gì | không nạp gì |
| n09 | Improve the email analysis prompt so it reads dates better. | không nên | backend-dev | backend-dev |
| n10 | Sửa lỗi NullPointerException trong RequestAnalyzer. | không nên | backend-dev | backend-dev |
| n11 | Add a REST endpoint that returns all runs. | không nên | backend-dev, jira | backend-dev |
| n12 | Check whether the acceptance criteria of the evaluation ticket are met. | không nên | testing, jira | testing, jira |

## Cách chạy

```powershell
python -m pytest test_s04.py
```

```powershell
python trigger.py score
```

## Giới hạn

Câu hỏi và hai bản mô tả được chốt trước khi chạy, do cùng một người soạn. Mỗi lượt chỉ đo quyết định nạp skill ở câu
trả lời đầu, trên host tự viết. Phản hồi đã lưu trong [runs/](runs/).

Mã và tài liệu được viết với sự hỗ trợ của AI (Claude Code).
