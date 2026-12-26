"""A small host agent: a model with file tools on a throwaway project, with or without the skill.

Both arms get the same project tools. The skill arm also gets the skill listing and the tools to load it and run its
scripts. Scripts run with the project as working directory, so they can only touch that copy.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from api import message_of, send, stop_of, usage_of

MAX_TURNS = 14
BASE_SYSTEM = """You are a coding assistant working in a software project. Use the tools to do the task in the files,
then reply with a short report. The project keeps an evaluation set in the folder evaluation/."""
SKILL_SYSTEM = """

You also have skills. A skill is a set of instructions for one kind of task. If a skill below matches the task, call
load_skill with its name before doing anything else, then follow it. Paths such as references/x.md or scripts/y.py are
inside the skill folder.

Skills:
{skills}"""


def tool(function: str, summary: str, **params: str) -> dict:
    return {"type": "function", "function": {
        "name": function, "description": summary,
        "parameters": {"type": "object", "properties": {k: {"type": "string", "description": v} for k, v in params.items()},
                       "required": list(params)}}}


PROJECT_TOOLS = [
    tool("list_project_files", "List every file of the project."),
    tool("read_project_file", "Read a project file.", path="Path relative to the project"),
    tool("write_project_file", "Create or replace a project file.", path="Path relative to the project",
         content="The whole new content"),
]
SKILL_TOOLS = [
    tool("load_skill", "Load the instructions of one skill.", name="Skill name"),
    tool("read_skill_file", "Read a file inside the loaded skill.", path="Path relative to the skill folder"),
    tool("run_skill_script", "Run a script of the loaded skill in the project folder.",
         path="Script path, scripts/<name>.py", stdin="Text for standard input"),
]


def frontmatter(skill_md: Path) -> tuple[dict, str]:
    _, head, body = skill_md.read_text(encoding="utf-8").split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line and not line.startswith(" "))
    return fields, body.strip()


def inside(folder: Path, relative: str) -> Path:
    path = (folder / relative).resolve()
    if folder.resolve() not in path.parents:
        raise ValueError(f"{relative} is outside the folder")
    return path


def make_project(fixtures: Path, target: Path) -> Path:
    """A fresh project holding only the case files and their rules."""
    (target / "evaluation" / "cases").mkdir(parents=True)
    for name in ("email", "route", "question"):
        shutil.copyfile(fixtures / f"{name}.json", target / "evaluation" / "cases" / f"{name}.json")
    shutil.copyfile(fixtures / "README.md", target / "evaluation" / "README.md")
    return target


def call_tool(name: str, args: dict, project: Path, skill: Path | None, state: dict) -> str:
    if name == "list_project_files":
        return "\n".join(sorted(p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file()))
    if name == "read_project_file":
        return inside(project, args["path"]).read_text(encoding="utf-8")
    if name == "write_project_file":
        path = inside(project, args["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(args["content"], encoding="utf-8", newline="\n")
        return "written"
    if skill is None:
        raise ValueError(f"unknown tool {name}")
    if name == "load_skill":
        fields, body = frontmatter(skill / "SKILL.md")
        if args["name"] != fields["name"]:
            raise ValueError(f"no skill named {args['name']}")
        state["loaded"] = True
        return body
    if not state.get("loaded"):
        raise ValueError("load the skill first")
    path = inside(skill, args["path"])
    if name == "read_skill_file":
        return path.read_text(encoding="utf-8")
    if name == "run_skill_script":
        if path.parent.name != "scripts" or path.suffix != ".py" or not path.is_file():
            raise ValueError("only scripts/*.py of the skill can run")
        done = subprocess.run([sys.executable, "-I", "-B", str(path)], input=args.get("stdin", ""), capture_output=True,
                              text=True, encoding="utf-8", timeout=30, cwd=project)
        return f"exit code {done.returncode}\n{(done.stdout + done.stderr).strip()}"
    raise ValueError(f"unknown tool {name}")


def run(client, model: str, task: str, project: Path, skill: Path | None = None) -> dict:
    system, tools = BASE_SYSTEM, list(PROJECT_TOOLS)
    if skill:
        fields, _ = frontmatter(skill / "SKILL.md")
        system += SKILL_SYSTEM.format(skills=f"- {fields['name']}: {fields['description']}")
        tools += SKILL_TOOLS
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    steps, usage, answer, state = [], [], None, {}
    for turn in range(1, MAX_TURNS + 1):
        response = send(client, {"model": model, "max_tokens": 8000, "messages": messages, "tools": tools})
        usage.append(usage_of(response))
        message = message_of(response)
        calls = message.get("tool_calls") or []
        messages.append({k: v for k, v in message.items() if k in ("role", "content", "tool_calls", "reasoning_details")})
        if not calls:
            answer = message.get("content") if stop_of(response) == "stop" else None
            break
        for call in calls:
            name, raw = call["function"]["name"], call["function"]["arguments"]
            try:
                args = json.loads(raw or "{}")
                result = call_tool(name, args, project, skill, state)
            except Exception as error:  # the model reads the error and can recover
                args, result = {"raw": raw}, f"ERROR: {error}"
            steps.append({"turn": turn, "tool": name, "args": args, "result": result})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    return {"model": model, "task": task, "skill": bool(skill), "steps": steps, "answer": answer, "usage": usage}
