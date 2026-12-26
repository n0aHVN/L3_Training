<!-- Two sections of docs/06-security.md of the Mock Project (claude-duet-lite), commit 9f6edb0. -->

## Threats and controls
| Threat | Control | Remaining risk |
|---|---|---|
| Prompt injection in email or event text | Treat as data; permissions enforced in code; injection tests | A summary can still be misleading |
| Unwanted side effect | `ASK` for drafts and new events; no send, update or delete tools | The user approves without reading |
| Token or secret leak | Encrypted storage, redaction, `.env` ignored by git (in place) | Someone with full access to this computer |
| Invented facts | Citation validation and abstention | A real source quoted out of context |
| Runaway cost | Turn, time, token, cost and repetition limits; daily cap; off switch (CDL-35) | Spending up to the cap |
| Network exposure | Backend and database bind to `127.0.0.1` (in place) | Other programs on this computer |
| Fake meeting email creates an event (CDL-29) | The app only prepares the event; one approval of the exact details, with the source email shown | A convincing fake is approved |
| Hidden instructions in a project document (CDL-30, CDL-39) | Chunks are data in the user turn; type and size limits on upload | A wrong fact in a document is quoted |
| Injection that stays in memory (CDL-37) | Email text alone cannot write memory; source and date kept; user can delete | A wrong entry until the user removes it |
| Untrusted worker output (CDL-21) | Parent validates source IDs and ignores instructions | Incomplete findings |

## OAuth scopes
| Scope | Why |
|---|---|
| `gmail.readonly` | Search and read |
| `gmail.compose` | Create drafts (CDL-24 only) |
| `calendar.events.readonly` | List events |
| `calendar.events` | Create events (CDL-29 only) |

`gmail.compose` also technically permits sending, so "no send" is enforced by our code: no send method or tool exists, and a test must prove it. Likewise `calendar.events` permits changing and deleting events, so our code exposes only create, with the same kind of test.
