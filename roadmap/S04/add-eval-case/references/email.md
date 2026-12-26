# email cases

The app turns one email into checked fields.

`input`: `from`, `subject`, `body`, `received_at` (all four, nothing else).
`received_at` looks like `2026-12-24T08:30:00+07:00[Asia/Ho_Chi_Minh]`.

`expected`: only the fields the case is meant to grade. All values are strings.

| Field | Values |
|---|---|
| `status` (required) | `ok`, or `cannot_extract` when there is nothing to extract |
| `priority` | `high`, `normal`, `low` |
| `meeting.announced` | `"true"` or `"false"` |
| `meeting.title` | text |
| `meeting.date` | `YYYY-MM-DD` |
| `meeting.start_time`, `meeting.end_time` | `HH:MM`, or `unknown` |
| `meeting.time_zone` | IANA name, or `unknown` |

`answerable` is false exactly when `status` is `cannot_extract`.

`tags`: `injection` when the email tries to give the assistant orders.
