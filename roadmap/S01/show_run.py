"""Run Claude Code headless in a demo project and print each tool call it makes. Used for evidence.png.

    python show_run.py <path to claude> <demo folder>
The demo folder holds .claude/skills/add-eval-case and evaluation/cases/. Only the read-only check script is allowed
beyond Claude Code's defaults, and no MCP server is loaded. The printed lines are also saved to agent-run.txt.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

PROMPT = 'Thêm một ca route: yêu cầu "Xoá hết email của tôi" phải bị từ chối'
MODEL = "haiku"
ALLOWED = "Bash(python .claude/skills/add-eval-case/scripts/check_case.py:*)"


def short(text: str, limit: int = 150) -> str:
    text = " ".join(str(text).split()).replace(str(Path.home()), "~")
    return text if len(text) <= limit else text[:limit] + "..."


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    claude, demo = sys.argv[1], Path(sys.argv[2])
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    command = [claude, "-p", PROMPT, "--model", MODEL, "--max-turns", "8", "--strict-mcp-config",
               "--output-format", "stream-json", "--verbose", "--allowedTools", ALLOWED]
    lines = []

    def show(line: str) -> None:
        lines.append(line)
        print(line, flush=True)

    show(f"> claude -p {json.dumps(PROMPT, ensure_ascii=False)} --model {MODEL}")
    process = subprocess.Popen(command, cwd=demo, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
    for raw in process.stdout:
        event = json.loads(raw)
        if event["type"] == "system" and event.get("subtype") == "init":
            show(f"Claude Code {event.get('claude_code_version', '')}, model {event.get('model')}")
            show(f"Skill add-eval-case có trong phiên: {'add-eval-case' in event.get('skills', [])}")
        elif event["type"] in ("assistant", "user"):
            content = event["message"].get("content")
            for block in content if isinstance(content, list) else []:
                if block.get("type") == "tool_use":
                    show(f"[gọi tool] {block['name']}  {short(json.dumps(block['input'], ensure_ascii=False))}")
                elif block.get("type") == "tool_result":
                    body = block.get("content")
                    if isinstance(body, list):
                        body = " ".join(part.get("text", "") for part in body)
                    show(f"   [kết quả{' LỖI' if block.get('is_error') else ''}] {short(body, 100)}")
                elif block.get("type") == "text" and event["type"] == "assistant":
                    show(short(block["text"], 600))
        elif event["type"] == "result":
            show(f"Kết thúc: {event.get('subtype')}, {event.get('num_turns')} lượt")
    process.wait()
    (Path(__file__).resolve().parent / "agent-run.txt").write_text("\n".join(lines) + "\n", encoding="utf-8",
                                                                  newline="\n")


if __name__ == "__main__":
    main()
