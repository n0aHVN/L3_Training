"""A bounded agent loop: turn, token and time limits, and one explicit status for every stop reason."""
import time


def run_agent(call, model, task, tools, run_tool, *, max_turns=8, token_budget=6000, deadline_s=60,
              max_output=500, check=None, system=None, trim=lambda messages: messages, extra=None,
              log=lambda event: None, clock=time.monotonic):
    """call(body, timeout) sends one Messages API request. Returns {status, turns, tokens, seconds, text}."""
    # The conversation starts with only the task.
    messages = [{"role": "user", "content": task}]
    start, used, turns, text = clock(), 0, 0, ""

    # Log the final status and return it.
    def stop(status, detail=""):
        result = {"status": status, "turns": turns, "tokens": used, "seconds": round(clock() - start, 1),
                  "text": detail or text}
        log({"event": "stop", **result})
        return result

    while True:
        # The limits are checked in code before every call. The model has no say.
        if turns >= max_turns:
            return stop("max_turns_reached")
        if used >= token_budget:
            return stop("token_budget_exhausted")
        left = deadline_s - (clock() - start)
        if left <= 0:
            return stop("deadline_exceeded")

        body = {"model": model, "max_tokens": max_output, "tools": tools, "messages": trim(messages), **(extra or {})}
        if system:
            body["system"] = system
        # Send the conversation and the tool list to the model.
        try:
            reply = call(body, left)
            reason, content = reply["stop_reason"], reply["content"]
        except Exception as error:  # an HTTP error, a timeout or a reply without these fields
            if clock() - start >= deadline_s:  # the call was cut off by the time limit
                return stop("deadline_exceeded")
            return stop("api_error", f"{type(error).__name__}: {error}")

        # Count turns and tokens for the limits above.
        turns += 1
        usage = reply.get("usage") or {}
        used += usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
        text = "".join(b.get("text", "") for b in content if b.get("type") == "text") or text
        log({"event": "model", "turn": turns, "stop_reason": reason, "tokens_used": used})

        # The model asked for tools: run each one and send the results back.
        if reason == "tool_use":
            messages.append({"role": "assistant", "content": content})
            results = []
            for block in (b for b in content if b.get("type") == "tool_use"):
                try:
                    output, failed = run_tool(block["name"], block["input"]), False
                except Exception as error:  # the model gets the error and may correct itself
                    output, failed = f"{type(error).__name__}: {error}", True
                log({"event": "tool", "turn": turns, "name": block["name"], "input": block["input"],
                     "output": output[:200], "is_error": failed})
                results.append({"type": "tool_result", "tool_use_id": block["id"], "content": output,
                                "is_error": failed})
            messages.append({"role": "user", "content": results})  # OBSERVE: the next call sees them
        # Other stop reasons: continue on pause_turn, verify the work on end_turn, stop on the rest.
        elif reason == "pause_turn":
            messages.append({"role": "assistant", "content": content})  # send it back to continue
        elif reason == "end_turn":
            if check is None:
                return stop("model_done")  # nothing to verify with: only the model says so
            problem = check()  # EVALUATE: code decides whether the work is really done
            log({"event": "check", "turn": turns, "passed": problem is None, "detail": problem or ""})
            if problem is None:
                return stop("verified_done")
            messages.append({"role": "assistant", "content": content or [{"type": "text", "text": "xong"}]})
            messages.append({"role": "user", "content": f"Chưa đạt: {problem}. Sửa tiếp."})
        elif reason == "max_tokens":
            return stop("output_truncated")  # never treated as success
        elif reason == "refusal":
            return stop("refused_needs_human")  # no retry with other wording
        elif reason == "stop_sequence":
            return stop("stop_sequence_hit")
        else:
            return stop(f"unhandled_stop_reason:{reason}")
