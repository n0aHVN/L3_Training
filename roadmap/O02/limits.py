"""One budget shared by all workers, one owner of retries, and one circuit breaker."""
import random
import threading
import time

from api import ApiError

TRANSIENT = {0, 408, 429, 500, 502, 503, 504, 529}  # 0: timeout. Everything else is permanent and never retried.


# Raised when a shared limit is used up. It names the limit, so the final status can name it too.
class BudgetOut(Exception):
    pass


# Five limits in one object. Every worker uses the same one, so the limits hold for the whole run.
class Budget:
    def __init__(self, limits: dict, price: dict, clock=time.monotonic):
        self.limits, self.price, self.clock, self.start = limits, price, clock, clock()
        self.used = {"steps": 0, "tokens": 0, "cost_usd": 0.0, "branches": 0}
        self.lock = threading.Lock()

    def left_seconds(self) -> float:
        return self.limits["seconds"] - (self.clock() - self.start)

    # Ask before each model call ("steps") or new worker ("branches"). Refused when a limit is reached.
    def take(self, what: str) -> None:
        with self.lock:
            if self.left_seconds() <= 0:
                raise BudgetOut("seconds")
            for name in ("tokens", "cost_usd", what):
                if self.used[name] >= self.limits[name]:
                    raise BudgetOut(name)
            self.used[what] += 1

    # Book what a finished call really used. The provider's own cost is used when it sends one.
    def book(self, usage: dict) -> None:
        tokens_in = sum(usage.get(k) or 0 for k in
                        ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        tokens_out = usage.get("output_tokens") or 0
        cost = usage.get("cost")
        if cost is None:
            cost = (tokens_in * self.price["input"] + tokens_out * self.price["output"]) / 1_000_000
        with self.lock:
            self.used["tokens"] += tokens_in + tokens_out
            self.used["cost_usd"] = round(self.used["cost_usd"] + cost, 6)


# Closed: normal. Open: refuse at once after repeated failures. Half-open: let one call through as a test.
class Breaker:
    def __init__(self, opens_after: int, half_open_after_s: float, clock=time.monotonic):
        self.opens_after, self.wait, self.clock = opens_after, half_open_after_s, clock
        self.failures, self.opened_at, self.testing, self.lock = 0, None, False, threading.Lock()

    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        return "half_open" if self.clock() - self.opened_at >= self.wait else "open"

    def allow(self) -> bool:
        with self.lock:
            state = self.state()
            if state == "half_open" and not self.testing:
                self.testing = True
                return True
            return state == "closed"

    def report(self, ok: bool) -> None:
        with self.lock:
            self.failures = 0 if ok else self.failures + 1
            if ok:
                self.opened_at = None
            elif self.failures >= self.opens_after:
                self.opened_at = self.clock()
            self.testing = False


# Wrap a model call with budget, breaker and retries. This is the only place that retries.
class Guard:
    def __init__(self, call, budget: Budget, breaker: Breaker, config: dict, log, sleep=time.sleep, rand=random.random):
        self.call, self.budget, self.breaker, self.config, self.log = call, budget, breaker, config, log
        self.sleep, self.rand, self.retries, self.lock = sleep, rand, 0, threading.Lock()

    # The server's retry-after wins. Otherwise the wait doubles each time, with a random part.
    def wait_time(self, attempt: int, error: ApiError) -> float:
        rule = self.config["retry"]
        if error.retry_after is not None:
            return error.retry_after
        return min(rule["max_wait_s"], rule["base_s"] * 2 ** (attempt - 1)) * (0.5 + self.rand() / 2)

    # Take one retry from the retry budget of the whole run. False when it is not allowed.
    def may_retry(self, attempt: int, error: ApiError) -> bool:
        with self.lock:
            rule = self.config["retry"]
            if error.status not in TRANSIENT or attempt > rule["per_call"] or self.retries >= rule["per_run"]:
                return False
            self.retries += 1
            return True

    # The guarded call of one worker. "deadline" is the clock time at which this worker must stop.
    def for_worker(self, worker: str, deadline: float):
        def call(body: dict, timeout: float) -> dict:
            attempt = 1
            while True:
                if not self.breaker.allow():
                    raise RuntimeError("circuit breaker is open")
                self.budget.take("steps")
                left = min(timeout, self.config["call_timeout_s"], self.budget.left_seconds(),
                           deadline - self.budget.clock())
                try:
                    if left <= 0:
                        raise ApiError(0, "the worker's time is used up")
                    reply = self.call(body, left)
                except ApiError as error:
                    self.breaker.report(False)
                    wait = self.wait_time(attempt, error)
                    fits = wait < min(deadline - self.budget.clock(), self.budget.left_seconds())
                    retry = fits and self.may_retry(attempt, error)
                    self.log({"event": "call_failed", "worker": worker, "attempt": attempt, "error": str(error),
                              "kind": "transient" if error.status in TRANSIENT else "permanent",
                              "retry_in_s": round(wait, 2) if retry else None, "breaker": self.breaker.state()})
                    if not retry:
                        raise
                    self.sleep(wait)
                    attempt += 1
                    continue
                self.breaker.report(True)
                self.budget.book(reply.get("usage") or {})
                return reply
        return call
