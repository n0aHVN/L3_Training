"""The host, with a fake model: no key and no network."""
import json
from pathlib import Path

import agent
import trace_skill

SKILL = Path(__file__).parent / "bug-report-triage"


def call(function, **args):
    return {"id": function, "type": "function", "function": {"name": function, "arguments": json.dumps(args)}}


class FakeModel:
    def __init__(self, *turns):
        self.turns, self.bodies = list(turns), []

    def __call__(self, body):
        self.bodies.append(json.loads(json.dumps(body)))
        calls = self.turns.pop(0)
        message = {"content": None, "tool_calls": calls} if calls else {"content": "done"}
        return {"model": "v/m", "choices": [{"finish_reason": "tool_calls" if calls else "stop", "message": message}]}


def test_each_tier_enters_the_context_only_when_asked():
    model = FakeModel([call("load_skill", name="bug-report-triage")],
                      [call("read_file", skill="bug-report-triage", path="references/conventions.md")],
                      [call("run_script", skill="bug-report-triage", path="scripts/validate_records.py",
                            stdin='{"reports": [], "results": []}')],
                      [])
    result = agent.run(model, "v/m", "triage", trace_skill.skills())
    assert [t["tier"] for t in result["trace"]] == [1, 2, 3, 3]
    first = json.dumps(model.bodies[0]["messages"])
    assert "Turns raw customer bug reports" in first
    assert "## Validation loop" not in first and "Team conventions" not in first
    assert result["messages"][-1]["content"] == "OK"
    assert "def record_errors" not in json.dumps(result["messages"])


def test_files_outside_the_skill_and_non_scripts_are_refused():
    skills = trace_skill.skills()
    model = FakeModel([call("load_skill", name="bug-report-triage")],
                      [call("read_file", skill="bug-report-triage", path="../agent.py"),
                       call("run_script", skill="bug-report-triage", path="references/conventions.md", stdin="")],
                      [])
    result = agent.run(model, "v/m", "x", skills)
    assert [t["tier"] for t in result["trace"]] == [1, 2, 0, 0]


def test_the_host_stops_after_its_turn_cap():
    model = FakeModel(*[[call("load_skill", name="bug-report-triage")]] * 3)
    result = agent.run(model, "v/m", "x", trace_skill.skills(), max_turns=3)
    assert result["turns"] == 3 and result["answer"] is None


def test_skill_md_stays_under_the_recommended_size():
    lines = (SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) < 500
    _, body = agent.frontmatter(SKILL / "SKILL.md")
    assert len(body) / 4 < 5000  # about 4 characters per token
