"""Every limit is tested on its own with a fake model. Retry waits are recorded, not slept."""
import copy
import json
import threading
import time
from pathlib import Path

import pytest

from api import ApiError
from limits import Breaker, Budget, BudgetOut, Guard
from scan import CONFIG, scan

ROOT = Path(__file__).resolve().parent
OK = {"stop_reason": "end_turn", "content": [{"type": "text", "text": "DEBUG = True is risky."}],
      "usage": {"input_tokens": 100, "output_tokens": 20}}


def config(**budget):
    new = copy.deepcopy(CONFIG)
    new["budget"].update(budget)
    return new


# A guard around a list of replies or errors, with the waits it asked for.
def guard(*replies):
    left, waits = list(replies), []

    def call(body, timeout):
        item = left.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    g = Guard(call, Budget(CONFIG["budget"], CONFIG["price_usd_per_million"]), Breaker(**CONFIG["breaker"]),
              CONFIG, lambda e: None, sleep=waits.append, rand=lambda: 1.0)
    return g, g.for_worker("w", time.monotonic() + 100), waits


def test_a_healthy_run_is_complete():
    result = scan(lambda b, t: OK, "m")
    assert result["status"] == "COMPLETE" and len(result["results"]) == 3 and not result["missing"]


@pytest.mark.parametrize("limit, value", [("seconds", 0), ("steps", 1), ("tokens", 100), ("cost_usd", 0.0001),
                                          ("branches", 1)])
def test_each_budget_ends_in_partial_and_is_named(limit, value):
    result = scan(lambda b, t: OK, "m", {**config(**{limit: value}), "concurrency": 1})
    assert result["status"] == "PARTIAL" and all(limit in m["reason"] for m in result["missing"])
    assert len(result["results"]) == (0 if limit == "seconds" else 1)


def test_a_failed_worker_is_named_and_the_others_are_kept():
    def call(body, timeout):
        if "Scan these permissions" in body["messages"][0]["content"]:
            raise ApiError(400, "bad request")
        return OK
    result = scan(call, "m")
    assert [m["worker"] for m in result["missing"]] == ["permissions"] and result["status"] == "PARTIAL"
    assert set(result["results"]) == {"dependencies", "settings"}


def test_no_more_workers_at_once_than_the_cap():
    now, most, lock = [0], [0], threading.Lock()

    def call(body, timeout):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.05)
        with lock:
            now[0] -= 1
        return OK
    scan(call, "m")
    assert most[0] == CONFIG["concurrency"]


def test_each_worker_has_its_own_time_limit():
    slow = copy.deepcopy(CONFIG)
    slow["worker"]["seconds"] = 0.2

    def hangs(body, timeout):
        if "Scan these settings" not in body["messages"][0]["content"]:
            return OK
        time.sleep(timeout)
        raise ApiError(0, "no answer")
    result = scan(hangs, "m", slow)
    assert [m["worker"] for m in result["missing"]] == ["settings"] and result["used"]["seconds"] < 2


def test_each_worker_has_its_own_step_limit():
    result = scan(lambda b, t: {**OK, "stop_reason": "pause_turn"}, "m", config(steps=100))
    assert result["used"]["steps"] == 3 * CONFIG["worker"]["max_turns"]
    assert all("max_turns_reached" in m["reason"] for m in result["missing"])


def test_summaries_are_short():
    long = {**OK, "content": [{"type": "text", "text": "x" * 5000}]}
    assert all(len(s) == CONFIG["worker"]["summary_chars"] for s in scan(lambda b, t: long, "m")["results"].values())


def test_transient_errors_wait_longer_each_time_and_obey_retry_after():
    _, call, waits = guard(ApiError(503), ApiError(529), OK)
    assert call({}, 5) == OK and waits == [0.5, 1.0]
    _, call, waits = guard(ApiError(429, retry_after=3), OK)
    assert call({}, 5) == OK and waits == [3]


def test_permanent_errors_and_an_empty_retry_budget_are_not_retried():
    _, call, waits = guard(ApiError(401), OK)
    with pytest.raises(ApiError):
        call({}, 5)
    g, call, more = guard(ApiError(503), OK)
    g.retries = CONFIG["retry"]["per_run"]
    with pytest.raises(ApiError):
        call({}, 5)
    assert waits == [] and more == []


def test_the_breaker_opens_then_lets_one_test_call_through():
    now = [0.0]
    breaker = Breaker(3, 20, clock=lambda: now[0])
    for _ in range(3):
        breaker.report(False)
    assert breaker.state() == "open" and not breaker.allow()
    now[0] = 21.0
    assert breaker.state() == "half_open" and breaker.allow() and not breaker.allow()
    breaker.report(True)
    assert breaker.state() == "closed" and breaker.allow()


def test_an_open_breaker_refuses_the_call_at_once():
    g, call, _ = guard(OK)
    for _ in range(3):
        g.breaker.report(False)
    with pytest.raises(RuntimeError, match="breaker"):
        call({}, 5)
    assert g.budget.used["steps"] == 0


def test_the_saved_failure_run_names_the_missing_worker():
    saved = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert saved["healthy"]["status"] == "COMPLETE" and saved["worker_fails"]["status"] == "PARTIAL"
    assert [m["worker"] for m in saved["worker_fails"]["missing"]] == ["permissions"]
