"""The same task with the whole history and with a context budget, then a cut-off run resumed from memory."""
import json
import sys
from pathlib import Path

from agent import run_agent
from api import make_call, model_name
from memory import Memory

ROOT = Path(__file__).resolve().parent
# A small window that stands in for the model's real one, so the demo reaches it. Compact at 75% of it.
CONTEXT_LIMIT, COMPACT_AT = 4000, 0.75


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


# System prompt and tools never change between turns, so a provider can cache this prefix.
SYSTEM = [{"type": "text", "text": "Bạn là trợ lý vận hành. Trả lời ngắn, bằng tiếng Việt.",
           "cache_control": {"type": "ephemeral"}}]
TEXT = {"type": "string"}
TOOLS = [tool("read_log", "Read one log file.", file=TEXT),
         tool("save_note", "Save or update the finding of one file in long-term memory.", file=TEXT, note=TEXT)]


# The task plus what memory already holds.
def with_memory(task: str, memory: Memory) -> str:
    lines = "\n".join(memory.lines())
    if not lines:
        return task
    return f"{task}\n\nGhi chú đã lưu trong memory (file đã có ghi chú thì không đọc lại):\n{lines}"


# A fresh context is told which files memory already covers, so it reads only the others.
def resume_task(memory: Memory) -> str:
    left = [name for name in LOGS if name not in memory.load()]
    todo = f"Còn phải đọc: {', '.join(left)}. Đọc xong mỗi file thì gọi save_note." if left else (
        "Mọi file đã có ghi chú, không đọc lại file nào.")
    notes = "\n".join(memory.lines()) or "- (chưa có)"
    return (f"Làm tiếp việc đang dở: tìm dịch vụ bị lỗi trong các file log. Ghi chú đã lưu:\n{notes}\n{todo} "
            "Cuối cùng trả lời: dịch vụ nào lỗi và lỗi gì.")


# Make the function that shrinks what is sent to the model.
def compact(memory: Memory, sizes: list, limit: int = CONTEXT_LIMIT, cuts: list | None = None):
    """Nothing is touched until the last request reached 75% of the limit. Then old tool results are dropped
    for good: the request holds the task, the notes of that moment and everything since the cut."""
    state = {"at": 0, "head": ""}

    def trim(messages: list) -> list:
        if len(messages) >= 3 and sizes and sizes[-1] >= limit * COMPACT_AT and state["at"] != len(messages) - 2:
            state["at"], state["head"] = len(messages) - 2, with_memory(TASK, memory)
            if cuts is not None:
                cuts.append({"turn": len(sizes) + 1, "tokens_before": sizes[-1], "messages_dropped": state["at"] - 1})
        if not state["at"]:
            return messages
        return [{"role": "user", "content": state["head"]}, *messages[state["at"]:]]

    return trim


# Run the task once in a new context.
def one_run(label: str, call, model: str, memory: Memory, clean: bool, max_turns: int = 14) -> dict:
    events, sizes, cached, read, cuts = [], [], [], [], []

    # Execute a tool call. A note goes to the memory file at once.
    def run_tool(name, args):
        if name == "read_log":
            read.append(args["file"])
            return LOGS[args["file"]]
        if name == "save_note":
            if args["file"] not in LOGS:
                raise ValueError(f"unknown file; files: {', '.join(LOGS)}")
            note = args["note"].removeprefix(f"{args['file']}:").strip()  # the key already names the file
            return memory.save(args["file"], note, source=args["file"])
        raise ValueError(f"unknown tool {name}")

    # Record the size of every request and how much of it came from the cache.
    def counted(body, timeout):
        reply = call(body, timeout)
        usage = reply["usage"]
        hit = usage.get("cache_read_input_tokens") or 0
        sizes.append(usage["input_tokens"] + hit + (usage.get("cache_creation_input_tokens") or 0))
        cached.append(hit)
        return reply

    task = resume_task(memory) if memory.load() else TASK
    trim = compact(memory, sizes, cuts=cuts) if clean else lambda messages: messages
    # Parallel tool calls are off, so there are old turns to drop.
    result = run_agent(counted, model, task, TOOLS, run_tool, system=SYSTEM, trim=trim, max_turns=max_turns,
                       token_budget=60000, deadline_s=120, max_output=1500, log=events.append,
                       extra={"tool_choice": {"type": "auto", "disable_parallel_tool_use": True}})
    events.insert(0, {"event": "start", "model": model, "task": task})
    events.extend({"event": "compaction", **c} for c in cuts)
    (ROOT / "runs" / f"{label}.jsonl").write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
    right = "payment" in result["text"].lower() and "pool" in result["text"].lower()
    return {"status": result["status"], "correct": right, "files_read": read, "input_tokens_per_turn": sizes,
            "input_tokens_total": sum(sizes), "largest_context": max(sizes, default=0),
            "cache_read_tokens": sum(cached), "compactions": cuts, "notes": len(memory.lines()),
            "answer": result["text"]}


# Run all four and save the comparison.
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    (ROOT / "runs").mkdir(exist_ok=True)
    call, model = make_call(), model_name()
    report = {"model": model, "context_limit": CONTEXT_LIMIT, "compact_at": COMPACT_AT}
    # "before" and "after" start with an empty memory each.
    for label, clean in (("before", False), ("after", True)):
        memory = Memory(ROOT / "memory", f"demo-{label}")
        memory.clear()
        report[label] = one_run(label, call, model, memory, clean)
    # "cut" is stopped after four turns. "resume" is a new context for the same user with only the memory.
    memory = Memory(ROOT / "memory", "demo-cut")
    memory.clear()
    report["cut"] = one_run("cut", call, model, memory, True, max_turns=4)
    report["resume"] = one_run("resume", call, model, memory, True)
    (ROOT / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for label in ("before", "after", "cut", "resume"):
        r = report[label]
        print(label, r["status"], r["correct"], r["input_tokens_total"], r["largest_context"],
              r["input_tokens_per_turn"], "read:", r["files_read"], "cuts:", len(r["compactions"]),
              "cache:", r["cache_read_tokens"])


if __name__ == "__main__":
    main()
