"""Run: python .claude/hooks/test_block_env.py (feeds the hook the JSON Claude Code would send)."""
import json
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).with_name("block_env.py")
BLOCK, ALLOW = 2, 0

CASES = [
    (BLOCK, {"file_path": r"D:\AI\L3_Training\.env"}),
    (BLOCK, {"file_path": "/repo/sub/.ENV.local"}),
    (BLOCK, {"command": "cat .env"}),
    (BLOCK, {"command": "Get-Content -Path .\\.env"}),
    (BLOCK, {"command": "cat .e*"}),
    (BLOCK, {"command": "cp .env /tmp/x"}),
    (BLOCK, {"command": "grep -rn OPENROUTER ."}),
    (BLOCK, {"command": "rg -uu KEY"}),
    (BLOCK, {"pattern": "KEY", "path": ".env"}),
    (BLOCK, {"pattern": "KEY", "glob": "*"}),
    (BLOCK, {"pattern": "KEY", "glob": ".en?"}),
    (BLOCK, {"files": [{"path": "/repo/.env", "as": "a.txt"}]}),
    (ALLOW, {"command": "git status --porcelain"}),
    (ALLOW, {"command": "python -m pytest -q"}),
    (ALLOW, {"command": "cat .env.example"}),
    (ALLOW, {"command": "ls .venv/Scripts; node -e 'process.env.PATH'"}),
    (ALLOW, {"command": "grep -n KEY DoD/G1-Prompt/g1/api.py"}),
    (ALLOW, {"file_path": "DoD/G1-Prompt/g1/api.py"}),
    (ALLOW, {"pattern": r"\.env", "glob": "*.py"}),
    (ALLOW, {"file_path": "README.md", "content": "Điền key vào .env"}),
]


def main() -> None:
    failed = []
    for expected, tool_input in CASES:
        payload = json.dumps({"tool_name": "x", "tool_input": tool_input}, ensure_ascii=False)
        got = subprocess.run([sys.executable, str(HOOK)], input=payload.encode("utf-8"), capture_output=True)
        if got.returncode != expected:
            failed.append((expected, got.returncode, tool_input, got.stderr.decode(errors="replace")))
    for item in failed:
        print("FAIL", item)
    print(f"{len(CASES) - len(failed)}/{len(CASES)} passed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
