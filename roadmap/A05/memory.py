"""Long-term memory behind a tool: one file per user, updated in place, with source and date, no secrets."""
import json
import re
from datetime import date
from pathlib import Path

# Text that looks like a credential is never written to memory.
SECRET = re.compile(r"sk-[A-Za-z0-9_-]{8,}|bearer\s+\S{8,}|"
                    r"(api[_ -]?key|password|passwd|secret|token)\s*[=:]\s*\S+", re.IGNORECASE)


class Memory:
    def __init__(self, root: Path, user: str):
        # The user comes from the program, never from the model, so one user cannot reach another's file.
        if not re.fullmatch(r"[a-z0-9-]+", user):
            raise ValueError("bad user id")
        self.file, self.notes = root / f"{user}.json", root / f"{user}.notes.md"

    # Read everything stored for this user.
    def load(self) -> dict:
        return json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else {}

    # One entry per key: saving the same key again replaces it instead of adding a second line.
    def save(self, key: str, note: str, source: str, today: str = "") -> str:
        if SECRET.search(f"{key} {note}"):
            raise ValueError("refused: this looks like a credential")
        data = self.load()
        existed = key in data
        data[key] = {"note": note, "source": source, "date": today or date.today().isoformat()}
        # Written on every save, so a run that is cut off keeps what it already learned.
        self.file.parent.mkdir(parents=True, exist_ok=True)
        part = self.file.with_suffix(".tmp")
        part.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        part.replace(self.file)
        self.notes.write_text("".join(f"{line}\n" for line in self.lines()), encoding="utf-8")
        return "updated" if existed else "saved"

    # The entries as short lines for the prompt and for notes.md.
    def lines(self) -> list:
        return [f"- {key}: {v['note']} (nguồn: {v['source']}, {v['date']})" for key, v in self.load().items()]

    def clear(self) -> None:
        self.file.unlink(missing_ok=True)
        self.notes.unlink(missing_ok=True)
