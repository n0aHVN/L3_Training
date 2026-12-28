"""The same task twice: keep the whole history, or keep only the notes and the newest exchange."""
import json
import sys
from pathlib import Path

from agent import run_agent
from api import make_call

ROOT = Path(__file__).resolve().parent
MODEL = "anthropic/claude-haiku-5.5"


# Build a fake log of 40 lines, optionally with one error.
def log_text(service: str, bad: str = "") -> str:
    lines = [f"10:{i:02d}:00 {service} INFO request {1000 + i} handled in {20 + i % 7} ms" for i in range(40)]
    if bad:
        lines[23] = f"10:23:00 {service} ERROR {bad}"
    return "\n".join(lines)


# Four logs (only payment has an error) and the task.
LOGS = {"auth.log": log_text("auth"), "cart.log": log_text("cart"),
        "payment.log": log_text("payment", "database connection pool exhausted (size=5)"),
        "mail.log": log_text("mail")}
TASK = ("Tìm dịch vụ bị lỗi trong các file log: " + ", ".join(LOGS) + ". Đọc từng file một. "
        "Đọc xong mỗi file thì gọi save_note ghi một dòng kết luận, rồi mới đọc file tiếp theo. "
        "Đọc đủ bốn file rồi trả lời: dịch vụ nào lỗi và lỗi gì.")


# Build one tool definition.
def tool(name, description, **properties):
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": properties, "required": list(properties),
                             "additionalProperties": False}}


TEXT = {"type": "string"}
# The two tools: read a log and save a one-line note.
TOOLS = [tool("read_log", "Read one log file.", file=TEXT),
         tool("save_note", "Write the finding of one file to notes.md.", file=TEXT, note=TEXT)]


# Make the function that shrinks what is sent to the model.
def compact(notes: list):
    """Old turns are dropped. The request holds the task, the notes so far and only the newest exchange."""
    def trim(messages: list) -> list:
        if len(messages) < 3:
            return messages
        done = "".join(f"\n- {n}" for n in notes) or "\n- (chưa có)"
        head = f"{TASK}\n\nGhi chú đã lưu trong notes.md (file đã có ghi chú thì không đọc lại):{done}"
        return [{"role": "user", "content": head}, *messages[-2:]]

    return trim


# Run the task once, with or without compaction.
def one_run(label: str, call, clean: bool) -> dict:
    notes, events, sizes = [], [], []

    # Execute a tool call. Notes are kept in a list during the run.
    def run_tool(name, args):
        if name == "read_log":
            return LOGS[args["file"]]
        if name == "save_note":
            notes.append(f"{args['file']}: {args['note']}")
            return "saved"
        raise ValueError(f"unknown tool {name}")

    # Record the input tokens of every model call.
    def counted(body, timeout):
        reply = call(body, timeout)
        sizes.append(reply["usage"]["input_tokens"])
        return reply

    # Parallel tool calls are off, so there are old turns to drop.
    result = run_agent(counted, MODEL, TASK, TOOLS, run_tool, trim=compact(notes) if clean else lambda m: m,
                       max_turns=14, token_budget=60000, deadline_s=120, max_output=1500, log=events.append,
                       extra={"tool_choice": {"type": "auto", "disable_parallel_tool_use": True}})
    # Save the log and the notes after the run.
    (ROOT / "runs" / f"{label}.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
    (ROOT / "runs" / f"{label}.notes.md").write_text("".join(f"- {n}\n" for n in notes), encoding="utf-8")
    right = "payment" in result["text"].lower() and "pool" in result["text"].lower()
    return {"status": result["status"], "correct": right, "input_tokens_per_turn": sizes,
            "input_tokens_total": sum(sizes), "largest_context": max(sizes), "notes": len(notes),
            "answer": result["text"]}


# Run both ways and save the comparison.
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    (ROOT / "runs").mkdir(exist_ok=True)
    call = make_call()
    report = {"model": MODEL, "before": one_run("before", call, False), "after": one_run("after", call, True)}
    (ROOT / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for label in ("before", "after"):
        r = report[label]
        print(label, r["status"], r["correct"], r["input_tokens_total"], r["largest_context"],
              r["input_tokens_per_turn"])


if __name__ == "__main__":
    main()
