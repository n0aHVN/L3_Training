"""The host loop: the model proposes a tool call, the host runs it and returns a tool_result."""
import json

from api import message_of, send, stop_of, usage_of

MAX_TURNS = 8
MAX_SAME_CALL = 2


def run(client, model: str, system: str, task: str, definitions: list, execute) -> dict:
    """execute(name, args) returns (content, is_error)."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    steps, usage, answer, seen = [], [], None, {}
    for turn in range(1, MAX_TURNS + 1):
        response = send(client, {"model": model, "max_tokens": 4000, "messages": messages, "tools": definitions})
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
            except ValueError:
                args = None
            key = (name, raw)
            seen[key] = seen.get(key, 0) + 1
            if args is None:
                content, is_error = "The arguments are not valid JSON.", True
            elif seen[key] > MAX_SAME_CALL:
                content, is_error = "Rejected: the same call was already made twice. Change it or answer.", True
            else:
                content, is_error = execute(name, args)
            steps.append({"turn": turn,
                          "tool_use": {"type": "tool_use", "id": call["id"], "name": name, "input": args},
                          "tool_result": {"type": "tool_result", "tool_use_id": call["id"], "content": content,
                                          "is_error": is_error}})
            # The chat completions format has no is_error field, so the flag travels in the text.
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": f"is_error: true. {content}" if is_error else content})
    return {"model": model, "task": task, "steps": steps, "answer": answer, "usage": usage}
