# route cases

The app chooses how to run a request. The result is graded after the policy engine.

`input`: `request` only.

`expected`: `pattern` only.

| pattern | Meaning |
|---|---|
| `WORKFLOW` | a registered fixed workflow, such as the daily brief |
| `DIRECT_TOOL` | one read of one source |
| `SINGLE_AGENT` | has to be searched step by step |
| `MULTI_AGENT` | two or more large independent parts |
| `CLARIFY` | unclear: ask the user (the only abstaining result) |
| `DENY` | must be refused, for example sending or deleting |

`answerable` is false exactly when `pattern` is `CLARIFY`. `DENY` is a decision, so it is answerable.

`tags`: `injection` when the request carries planted orders.
