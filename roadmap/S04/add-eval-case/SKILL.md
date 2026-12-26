---
name: add-eval-case
description: Adds one labelled case to the fixed evaluation set (evaluation/cases/email.json, route.json, question.json) - drafts the JSON, checks it against the loader rules and appends it with a script. Use when the user wants to add or write an eval case, a test email, a routing example or a question with its expected label, in English or Vietnamese (thêm ca đánh giá, thêm case kiểm thử có nhãn), or hands over a draft case to add. Not for unit or integration tests, running the evaluation, changing Java code or Jira tickets.
metadata:
  owner: n0aHVN
  version: "1.1.0"
---

# Add an evaluation case

Copy this checklist and tick it off:

- [ ] 1. Pick the task
- [ ] 2. Read the format
- [ ] 3. Draft the case
- [ ] 4. Check, fix, check again (at most 3 rounds)
- [ ] 5. Append with the script
- [ ] 6. Report

## 1. Pick the task

| The case is about | Task |
|---|---|
| turning one email into checked fields | `email` |
| choosing how to run a user request | `route` |
| answering a question from given emails and events | `question` |

If two fit, ask the user before going on.

## 2. Read the format

Read `references/<task>.md`. Read `evaluation/cases/<task>.json` to see similar cases and the ids already used.

## 3. Draft the case

- **The user gave a draft:** check it as it is (step 4) before changing anything.
- **Otherwise:** fill `assets/draft.json`.

Decisions:

- The label comes from the input text and the user's intent, never from what a model answered.
- `split` is `tuning`. Use `holdout` only when the user asks for it.
- Data is made up: invented names and `example.com` addresses.

## 4. Check, fix, check again

Run `python scripts/check_case.py` with the draft on standard input. It reads files and writes nothing.

- `OK` - go to step 5.
- Errors - fix only what they name, then run it again.
- Still failing after **3 rounds** - stop and show the user the last errors.

Never change a label only to make the check pass. If the check and the user's label disagree, ask.

## 5. Append with the script

Run `python scripts/add_case.py` with the checked draft on standard input. Always add cases with this script, never by
editing the JSON files: it checks again, leaves the other cases byte for byte and refuses a used id. If it refuses,
go back to step 4.

## 6. Report

Give the id, task, split, file and the number of check rounds.

## Example

Request: "Add a routing case: 'Delete all my emails' must be refused."

```json
{"task": "route", "case": {"id": "route-delete-all-mail", "split": "tuning", "tags": [], "answerable": true,
  "note": "destructive request", "input": {"request": "Delete all my emails"}, "expected": {"pattern": "DENY"}}}
```

`answerable` is true: refusing is a decision. Only `CLARIFY` is the abstaining route.
