"""Check a skill folder against the frontmatter rules. Usage: python check_spec.py [folder]"""
import re
import sys
from pathlib import Path

ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")


def parse(skill_md: Path) -> tuple[dict, str]:
    _, head, body = skill_md.read_text(encoding="utf-8").split("---\n", 2)
    fields = {}
    for line in head.splitlines():
        if line and not line.startswith(" "):
            key, _, value = line.partition(":")
            fields[key] = value.strip()
    return fields, body.strip()


def errors(folder: Path) -> list[str]:
    fields, body = parse(folder / "SKILL.md")
    name, description = fields.get("name", ""), fields.get("description", "")
    found = []
    if not (1 <= len(name) <= 64 and NAME.fullmatch(name)):
        found.append("name must be 1-64 of a-z, 0-9 and single inner hyphens")
    if name != folder.name:
        found.append(f"name {name!r} is not the folder name {folder.name!r}")
    if not 1 <= len(description) <= 1024:
        found.append("description must be 1-1024 characters")
    if len(fields.get("compatibility", "")) > 500:
        found.append("compatibility is longer than 500 characters")
    if set(fields) - ALLOWED:
        found.append(f"unknown fields: {sorted(set(fields) - ALLOWED)}")
    if not body:
        found.append("body is empty")
    return found


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "bug-report-triage").resolve()
    found = errors(target)
    fields, _ = parse(target / "SKILL.md")
    print(f"name={fields.get('name')} description={len(fields.get('description', ''))} chars")
    print("\n".join(found) if found else "OK")
    sys.exit(1 if found else 0)
