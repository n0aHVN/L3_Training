"""The main agent hands each service's log to its own subagent and checks what comes back."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agent import run_agent
from api import make_call

# Settings: this folder and the main agent's model.
ROOT = Path(__file__).resolve().parent
MODEL = "anthropic/claude-haiku-5.5"


# Build a fake log: 40 lines, all INFO except one ERROR at 10:23.
def log_text(service: str, error: str) -> str:
    lines = [f"10:{i:02d}:00 {service} INFO request {1000 + i} ok" for i in range(40)]
    lines[23] = f"10:23:00 {service} ERROR {error}"
    return "\n".join(lines)


# One log per service. A subagent can read only its own; the main agent never sees them.
LOGS = {"payment": log_text("payment", "database connection pool exhausted (size=5)"),
        "mail": log_text("mail", "SMTP certificate expired on 2026-12-27")}
# The user's request. This is the first message to the main agent.
TASK = ("Hai dịch vụ payment và mail đang lỗi. Giao cho subagent log-investigator, mỗi dịch vụ một bản mô tả "
        "việc, rồi tóm tắt nguyên nhân cho tôi trong tối đa ba dòng.")
# The main agent's only tool: a list of items, each with a service name and a brief (the subagent's task).
DELEGATE = {"name": "delegate",
            "description": "Run one log-investigator subagent per item, in parallel. Each sees only its service.",
            "input_schema": {"type": "object", "required": ["items"], "additionalProperties": False, "properties": {
                "items": {"type": "array", "items": {"type": "object", "required": ["service", "brief"],
                          "additionalProperties": False,
                          "properties": {"service": {"type": "string"}, "brief": {"type": "string"}}}}}}}
# The subagent's only tool. It takes no input, so the model cannot ask for another service's log.
READ_LOG = {"name": "read_log", "description": "Read the log of your service.",
            "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}}


# Read the subagent's definition from the .md file: the part between the --- lines holds the settings
# (name, description, tools, model), the rest is its system prompt.
def load_agent(path: Path = ROOT / "agents" / "log-investigator.md") -> dict:
    _, front, body = path.read_text(encoding="utf-8").split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in front.strip().splitlines())
    return {**fields, "tools": fields["tools"].split(", "), "prompt": body.strip()}


# Check a summary with plain code, no model. This only returns a label; it does not block a bad summary.
def verify(service: str, summary: str) -> str:
    """The main agent does not take a summary on trust: the quoted line must be in the log."""
    # The summary must be exactly three lines, with these names, in this order.
    lines = summary.strip().splitlines()
    if [l.split(":")[0] for l in lines] != ["Root cause", "Evidence", "Confidence"]:
        return "wrong format"
    # Take the text after "Evidence: " and look for it in the real log.
    evidence = lines[1].split(": ", 1)[1].strip()
    return "verified" if evidence in LOGS[service] else "evidence not found in the log"


# Run one subagent from start to finish.
def subagent(call, spec: dict, item: dict, events: list) -> dict:
    """A fresh context: its own system prompt, only its tool, only its service. Returns a summary."""
    # Log which service is handed over and with which brief.
    service = item["service"]
    events.append({"event": "delegate", "service": service, "brief": item["brief"], "tools": spec["tools"]})

    # Called when the subagent's model asks for a tool: refuse tools not listed in the .md file,
    # and always return this service's log only.
    def run_tool(name, args):
        if name not in spec["tools"]:
            raise PermissionError(f"{name} is not allowed for {spec['name']}")
        return LOGS[service]

    # Start a new agent loop. The brief is its first message, so it knows nothing of the main conversation.
    # Its events go to a list of its own, because two subagents run at the same time.
    mine = []
    result = run_agent(call, spec["model"], item["brief"], [READ_LOG], run_tool, system=spec["prompt"],
                       max_turns=3, token_budget=8000, max_output=400, log=mine.append)
    # Copy its events to the shared log, marked with the service name.
    events.extend({**e, "agent": service} for e in mine)
    # Only this short result goes back to the main agent: the summary, the check label and the token count.
    # The log and the subagent's messages stay behind.
    back = {"service": service, "status": result["status"], "summary": result["text"],
            "check": verify(service, result["text"]), "subagent_tokens": result["tokens"]}
    events.append({"event": "returned", **back})
    return back


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    # Prepare the API client, the subagent's definition and an empty event log.
    call, spec, events = make_call(), load_agent(), []

    # Called when the main agent's model asks for the delegate tool.
    def run_tool(name, args):
        items = args["items"]
        # Refuse any other tool and any unknown service. The model gets the error and may try again.
        if name != "delegate" or {i["service"] for i in items} - set(LOGS):
            raise ValueError(f"services: {', '.join(LOGS)}")
        # Run the subagents at the same time, wait for all of them, and return their results as one JSON text.
        with ThreadPoolExecutor(max_workers=2) as pool:  # independent: no subagent needs another's answer
            return json.dumps(list(pool.map(lambda i: subagent(call, spec, i, events), items)), ensure_ascii=False)

    # Start the main agent's loop. It delegates, reads the summaries and answers the user.
    result = run_agent(call, MODEL, TASK, [DELEGATE], run_tool, max_turns=4, max_output=800, log=events.append)
    # Save every event of the main agent and the subagents, one JSON object per line.
    (ROOT / "runs").mkdir(exist_ok=True)
    (ROOT / "runs" / "delegation.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
    # Print each subagent's result, then the main agent's final answer.
    for e in events:
        if e["event"] == "returned":
            print(e["service"], e["check"], e["subagent_tokens"], e["summary"].replace("\n", " | "))
    print(result["status"], "| main:", result["text"])


if __name__ == "__main__":
    main()
