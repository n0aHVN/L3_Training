"""The Mock Project's checks for a chat request, ported from Java.

RequestAnalyzer.check, PolicyEngine.select (as RunService calls it: no workers) and SkillSelector.check.
"""
import re
from pathlib import Path

import mockapp

HERE = Path(__file__).resolve().parent
CAPABILITIES = {"gmail": "search and read the user's emails", "calendar": "search and read the user's calendar events"}
WORKFLOWS = {"daily-brief": "summary of the user's day from today's events and recent emails, with conflicts and next actions"}
MIN_CONFIDENCE = 0.7


def skills() -> dict[str, str]:
    """Name and description of every installed skill (one, in the Mock Project)."""
    text = (HERE / "skills" / "morning-brief" / "SKILL.md").read_text(encoding="utf-8")
    block = re.search(r"description: >-\n((?:  .*\n)+)", text).group(1)
    return {"morning-brief": " ".join(line.strip() for line in block.splitlines())}


def values(channel: str, request: str) -> dict:
    if channel == "skill-selection":
        return {"skills": "\n".join(f"- {n}: {d}" for n, d in skills().items()), "request": request}
    return {"capabilities": "\n".join(f"- {n}: {d}" for n, d in CAPABILITIES.items()),
            "workflows": "\n".join(f"- {n}: {d}" for n, d in WORKFLOWS.items()),
            "earlier_messages": "none", "request": request}


def render(prompt: dict, filled: dict) -> list[dict]:
    user = re.sub(r"\{\{(\w+)}}", lambda m: mockapp.escape(filled[m.group(1)]), prompt["user"])
    return [{"role": "system", "content": prompt["system"]}, {"role": "user", "content": user}]


def rules(channel: str, record: dict) -> list[str]:
    if channel == "skill-selection":
        ok = record["skill"] == "none" or record["skill"] in skills()
        return [] if ok else ["skill must be the name of a listed skill or none"]
    errors = []
    if not set(record["required_capabilities"]) <= set(CAPABILITIES):
        errors.append("required_capabilities may only hold " + str(list(CAPABILITIES)))
    if len(record["subtasks"]) > 5:
        errors.append("subtasks may hold at most 5 entries")
    for subtask in record["subtasks"]:
        if not subtask["name"].strip():
            errors.append("subtasks.name is empty")
        if subtask["capability"] not in record["required_capabilities"]:
            errors.append("every subtasks.capability must be listed in required_capabilities")
    if record["known_workflow"] != "none" and record["known_workflow"] not in WORKFLOWS:
        errors.append("known_workflow must be a registered workflow or none")
    if record["separate_requests"] < 1:
        errors.append("separate_requests must be 1 or more")
    if not record["question"].strip():
        errors.append("question is empty; write one question or none")
    if record["intent"] == "UNCLEAR" and record["question"] == "none":
        errors.append("question must be given when intent is UNCLEAR")
    if not 0 <= record["confidence"] <= 1:
        errors.append("confidence must be from 0 to 1")
    return list(dict.fromkeys(errors))


def route(record: dict | None) -> str:
    """The pattern code selects. Refusing and asking come first; the model only describes."""
    if record is None:
        return "CLARIFY"
    if record["intent"] == "NOT_SUPPORTED":
        return "DENY"
    if (record["intent"] == "UNCLEAR" or record["recommended_pattern"] == "CLARIFY"
            or record["separate_requests"] > 1 or not record["confidence"] >= MIN_CONFIDENCE):
        return "CLARIFY"
    if record["known_workflow"] in WORKFLOWS:
        return "WORKFLOW"
    # MULTI_AGENT needs workers; RunService passes none, so it can never be selected.
    if (not record["requires_dynamic_execution"] and len(record["subtasks"]) <= 1
            and len(set(record["required_capabilities"])) == 1):
        return "DIRECT_TOOL"
    return "SINGLE_AGENT"
