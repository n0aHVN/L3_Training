"""Sample calls for block_mockproject.py. Run: python .claude/hooks/test_block_mockproject.py"""
from block_mockproject import reason

L3 = r"D:\AI\L3_Training"
MOCK = r"D:\LapTrinh\DuetMini"


def call(tool, cwd=L3, **tool_input):
    return {"tool_name": tool, "cwd": cwd, "tool_input": tool_input}


BLOCKED = [
    call("Write", file_path=MOCK + r"\README.md", content="x"),
    call("Edit", file_path="d:/laptrinh/duetmini/backend/pom.xml"),
    call("Write", file_path="/d/LapTrinh/DuetMini/new.txt"),
    call("Edit", file_path=r"D:\AI\..\LapTrinh\DuetMini\CLAUDE.md"),
    call("Write", cwd=MOCK, file_path="notes.md"),
    call("Bash", command="rm -rf /d/LapTrinh/DuetMini/docs"),
    call("Bash", command="cd /d/LapTrinh/DuetMini && git add ."),
    call("Bash", command="git -C /d/LapTrinh/DuetMini checkout -- ."),
    call("Bash", command="git -C /d/LapTrinh/DuetMini stash"),
    call("Bash", command="cd /d/LapTrinh/DuetMini && ./mvnw verify"),
    call("Bash", command="cd /d/LapTrinh && rm -r DuetMini"),
    call("Bash", command="echo hi > /d/LapTrinh/DuetMini/x.txt"),
    call("Bash", command="cd /d/LapTrinh/DuetMini && echo hi > x.txt"),
    call("Bash", command="cp notes.md /d/LapTrinh/DuetMini/"),
    call("Bash", command="sed -i 's/a/b/' /d/LapTrinh/DuetMini/README.md"),
    call("Bash", command="find /d/LapTrinh/DuetMini -name '*.class' -delete"),
    call("Bash", command="echo $(rm /d/LapTrinh/DuetMini/README.md)"),
    call("Bash", command="git status", cwd=MOCK) | {"tool_input": {"command": "git commit -am x"}},
    call("PowerShell", command=r"Set-Content D:\LapTrinh\DuetMini\a.txt hi"),
    call("PowerShell", command=r"Remove-Item -Recurse 'D:\LapTrinh\DuetMini\frontend'"),
    call("mcp__terminal__run_in_terminal", command=r"cd D:\LapTrinh\DuetMini; npm install"),
]

ALLOWED = [
    call("Read", file_path=MOCK + r"\README.md"),
    call("Grep", path=MOCK, pattern="scope"),
    call("Write", file_path=r"D:\AI\L3_Training\notes.md", content="about D:\\LapTrinh\\DuetMini"),
    call("Write", file_path=r"D:\LapTrinh\DuetMini-copy\a.txt"),
    call("Bash", command="ls /d/LapTrinh/DuetMini; git -C /d/LapTrinh/DuetMini status --porcelain | head -20"),
    call("Bash", command="cd /d/LapTrinh/DuetMini && git log --oneline | head -5 && git remote -v"),
    call("Bash", command="git -C /d/LapTrinh/DuetMini show HEAD:README.md > roadmap/readme-copy.md"),
    call("Bash", command="cd /d/LapTrinh/DuetMini && cat README.md > /d/AI/L3_Training/copy.md"),
    call("Bash", command="grep -E 'a|b' /d/LapTrinh/DuetMini/README.md 2>/dev/null"),
    call("Bash", command="git -C /d/LapTrinh/DuetMini grep -n SCOPE HEAD -- backend 2>&1 | head"),
    call("PowerShell", command=r"Get-Content D:\LapTrinh\DuetMini\README.md | Select-Object -First 5"),
    call("Bash", command="python -m pytest roadmap/P02"),
    call("Bash", command="rm -rf build"),
]

if __name__ == "__main__":
    failed = [("should block", c) for c in BLOCKED if not reason(c)]
    failed += [("should allow", c, reason(c)) for c in ALLOWED if reason(c)]
    for problem in failed:
        print(*problem)
    print(f"{len(BLOCKED) + len(ALLOWED) - len(failed)} of {len(BLOCKED) + len(ALLOWED)} samples passed")
    raise SystemExit(1 if failed else 0)
