"""A small host agent that loads skills in three tiers and records what entered the context.

Tier 1: name and description of every installed skill, always in the system prompt.
Tier 2: the body of SKILL.md, only after the model calls load_skill.
Tier 3: files read with read_file, and the output of scripts run with run_script.
"""
import json
import subprocess
import sys
from pathlib import Path

from api import message_of, send, stop_of, usage_of

MAX_TURNS = 10
SYSTEM = """You are an assistant with skills. A skill is a set of instructions for one kind of task.
If a skill below matches the task, call load_skill with its name before doing anything else, then follow it.
If none matches, answer directly without loading a skill.

Skills:
{skills}"""


def tool(function: str, summary: str, **params: str) -> dict:
    return {"type": "function", "function": {
        "name": function, "description": summary,
        "parameters": {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in params.items()},
                       "required": list(params)}}}


TOOLS = [
    tool("load_skill", "Load the instructions of one skill.", name="Skill name"),
    tool("read_file", "Read a file inside a loaded skill.", skill="Skill name", path="Path relative to the skill folder"),
    tool("run_script", "Run a Python script inside a loaded skill.", skill="Skill name",
         path="Script path, scripts/<name>.py", stdin="Text for standard input"),
]


def frontmatter(skill_md: Path) -> tuple[dict, str]:
    """The top-level single-line fields and the body."""
    _, head, body = skill_md.read_text(encoding="utf-8").split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line and not line.startswith(" "))
    return fields, body.strip()


def discover(folders: list[Path]) -> dict[str, Path]:
    return {frontmatter(f / "SKILL.md")[0]["name"]: f for f in folders}


def inside(folder: Path, relative: str) -> Path:
    path = (folder / relative).resolve()
    if folder.resolve() not in path.parents or not path.is_file():
        raise ValueError(f"{relative} is not a file inside the skill")
    return path


def call_tool(name: str, args: dict, skills: dict[str, Path], loaded: set[str]) -> tuple[int, str, str]:
    """Return the tier, a label and the text that enters the context."""
    if name == "load_skill":
        _, body = frontmatter(skills[args["name"]] / "SKILL.md")
        loaded.add(args["name"])
        return 2, f"{args['name']}/SKILL.md", body
    skill = args["skill"]
    if skill not in loaded:
        raise ValueError(f"load_skill {skill} first")
    path = inside(skills[skill], args["path"])
    if name == "read_file":
        return 3, f"{skill}/{args['path']}", path.read_text(encoding="utf-8")
    if name == "run_script":
        if path.parent.name != "scripts" or path.suffix != ".py":
            raise ValueError("only scripts/*.py can run")
        done = subprocess.run([sys.executable, "-I", str(path)], input=args.get("stdin", ""), capture_output=True,
                              text=True, encoding="utf-8", timeout=30, cwd=skills[skill])
        return 3, f"output of {skill}/{args['path']}", (done.stdout + done.stderr).strip() or f"exit {done.returncode}"
    raise ValueError(f"unknown tool {name}")


def run(client, model: str, task: str, skills: dict[str, Path], max_turns: int = MAX_TURNS) -> dict:
    listing = "\n".join(f"- {n}: {frontmatter(f / 'SKILL.md')[0]['description']}" for n, f in skills.items())
    system = SYSTEM.format(skills=listing) if skills else "You are an assistant."
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    trace = [{"turn": 0, "tier": 1, "what": f"name and description of {len(skills)} skills", "chars": len(listing)}]
    loaded, usage, answer = set(), [], None
    for turn in range(1, max_turns + 1):
        body = {"model": model, "max_tokens": 8000, "messages": messages,
                "provider": {"require_parameters": True}}
        if skills:
            body["tools"] = TOOLS
        response = send(client, body)
        usage.append(usage_of(response))
        message = message_of(response)
        calls = message.get("tool_calls") or []
        if not calls:
            answer = message.get("content") if stop_of(response) == "stop" else None
            break
        messages.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": calls})
        for call in calls:
            name, raw = call["function"]["name"], call["function"]["arguments"]
            try:
                tier, what, text = call_tool(name, json.loads(raw), skills, loaded)
            except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as e:
                tier, what, text = 0, f"rejected {name}", f"error: {e}"
            trace.append({"turn": turn, "tier": tier, "what": what, "chars": len(text)})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": text})
    return {"answer": answer, "loaded": sorted(loaded), "turns": len(usage), "trace": trace, "usage": usage,
            "messages": messages}
