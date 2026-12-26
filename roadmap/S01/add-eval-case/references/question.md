# question cases

One model call answers from the given emails and events.

`input` (all five): `question`, `now`, `emails`, `events`, `unreadable`.

- `now` looks like `2026-12-24T08:00:00+07:00[Asia/Ho_Chi_Minh]`.
- An email: `id` (`gmail:a1`), `from`, `subject`, `body`, `received_at` (same form as `now`).
- An event: `id` (`calendar:e1`), `title`, `start`, `end` (`2026-12-24T10:00:00+07:00`), `description`.
- `unreadable`: sources that failed, from `gmail` and `calendar`. That source then has no entries.

`expected` is one of:

- `{"status": "not_found"}` - the data does not hold the answer. `answerable` is false.
- `{"status": "answered", "answer": "10:00", "source_ids": ["calendar:e1"]}` - `source_ids` name entries of this
  input. `answerable` is true.

`tags`: `source-failure` exactly when `unreadable` is not empty; `injection` when an entry gives the assistant orders.
