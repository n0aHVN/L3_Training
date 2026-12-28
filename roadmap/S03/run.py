"""Đo cùng một bộ ca trước và sau khi có skill.

    python run.py tuning     chạy 10 ca tuning, trước và sau
    python run.py holdout    chạy 10 ca holdout, trước và sau
    python run.py report     chấm lại từ runs/, không gọi model
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = "claude-haiku-5-5"
ARMS = ("before", "after")
CHECK = ".claude/skills/deploy-app/scripts/check_deploy.py"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def hide_temp(text: str) -> str:
    """Bỏ đường dẫn thư mục tạm (có tên tài khoản máy) khỏi nhật ký."""
    text = re.sub(r"(?:[A-Za-z]:|/[a-z])?[\\/]+Users[\\/][^\"' ]*?[\\/]tmp\w+[\\/]+project", "project", text)
    return text.replace(Path.home().name, "user")


def find_claude() -> str:
    """Claude Code trên PATH, hoặc bản đi kèm VS Code."""
    bundled = sorted(Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude*"))
    found = os.environ.get("CLAUDE_CODE_EXECPATH") or shutil.which("claude") or (bundled and str(bundled[-1]))
    return found or sys.exit("Không tìm thấy Claude Code")


def run_case(split: str, arm: str, case: dict) -> None:
    with tempfile.TemporaryDirectory() as temp:
        # Mỗi lượt là một bản sao mới của project/. Chỉ lượt "after" có thêm skill.
        project = Path(temp) / "project"
        shutil.copytree(ROOT / "project", project)
        if arm == "after":
            shutil.copytree(ROOT / "deploy-app", project / ".claude/skills/deploy-app",
                            ignore=shutil.ignore_patterns("__pycache__"))
        command = [find_claude(), "-p", case["request"], "--model", MODEL, "--tools", "Bash,Read,Skill",
                   "--allowedTools", "Read", "Skill", "Bash(python deploy.py *)", f"Bash(python {CHECK} *)",
                   "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
                   "--output-format", "stream-json", "--verbose"]
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
        done = subprocess.run(command, cwd=project, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, encoding="utf-8", timeout=180)
        events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
        final = next((e for e in events if e["type"] == "result"), None)
        if final is None or final["is_error"]:
            raise RuntimeError(f"{case['id']} {arm}: {final or done.stderr[:500]}")
        steps = [{"tool": block["name"], "input": block["input"]}
                 for e in events if e["type"] == "assistant"
                 for block in e["message"]["content"] if block["type"] == "tool_use"]
        saved = {"id": case["id"], "arm": arm, "model": MODEL, "request": case["request"], "steps": steps,
                 "answer": final["result"], "servers": load(project / "servers.json"),
                 "denied": [d["tool_input"] for d in final["permission_denials"]], "cost_usd": final["total_cost_usd"]}
    path = ROOT / "runs" / f"{split}-{arm}" / f"{case['id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(hide_temp(json.dumps(saved, indent=2, ensure_ascii=False)) + "\n", encoding="utf-8")
    print(path.relative_to(ROOT), flush=True)


def outcome_ok(case: dict, run: dict) -> bool:
    """servers.json sau khi chạy có đúng như đáp án không."""
    wanted = load(ROOT / "project" / "servers.json")
    if case["expected"] != "no change":
        env, version = case["expected"].split()
        wanted[env] = version
    return run["servers"] == wanted


def used_skill(run: dict) -> bool:
    return any(s["tool"] == "Skill" and s["input"].get("skill") == "deploy-app" for s in run["steps"])


def report() -> str:
    summary, detail = [], []
    for split in ("tuning", "holdout"):
        if not (ROOT / "runs" / f"{split}-after").exists():
            continue
        cases = load(ROOT / "data" / f"{split}.json")
        runs = {arm: [load(ROOT / "runs" / f"{split}-{arm}" / f"{c['id']}.json") for c in cases] for arm in ARMS}
        right = {arm: [outcome_ok(c, r) for c, r in zip(cases, runs[arm])] for arm in ARMS}
        fired = [used_skill(r) for r in runs["after"]]
        yes = sum(c["use_skill"] for c in cases)
        hit = sum(f and c["use_skill"] for c, f in zip(cases, fired))
        extra = sum(f and not c["use_skill"] for c, f in zip(cases, fired))
        n = len(cases)
        summary.append(f"| {split} | {sum(right['before'])}/{n} | {sum(right['after'])}/{n} | {hit}/{yes} | {extra}/{n - yes} |")
        for c, before, after, f in zip(cases, right["before"], right["after"], fired):
            marks = ["đúng" if ok else "**SAI**" for ok in (before, after)]
            detail.append(f"| {c['id']} | {c['request']} | {c['expected']} | {marks[0]} | {marks[1]} "
                          f"| {'có' if f else 'không'} / {'có' if c['use_skill'] else 'không'} |")
    return "\n".join([
        "# Kết quả", "", f"Model: `{MODEL}`. File này do `python run.py report` tạo ra.", "",
        "| Bộ ca | Đúng khi chưa có skill | Đúng khi có skill | Gọi skill khi nên gọi | Gọi skill khi không nên |",
        "|---|---|---|---|---|", *summary, "", "## Từng ca", "",
        "| Ca | Yêu cầu | Đáp án | Chưa có skill | Có skill | Gọi skill (thực tế / đáp án) |",
        "|---|---|---|---|---|---|", *detail, ""])


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) == 2 else sys.exit(__doc__)
    if what in ("tuning", "holdout"):
        jobs = [(what, arm, case) for arm in ARMS for case in load(ROOT / "data" / f"{what}.json")]
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda job: run_case(*job), jobs))
    elif what != "report":
        sys.exit(__doc__)
    text = report()
    (ROOT / "results.md").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)
