"""Simple in-process hourly rate limiter for Spectre tool calls."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
import time


WINDOW_SECONDS = 60 * 60


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    remaining: int
    retry_after_seconds: int


class HourlyRateLimiter:
    def __init__(
        self,
        max_calls: int,
        now: Callable[[], float] | None = None,
    ) -> None:
        if max_calls <= 0:
            raise ValueError("max_calls must be greater than zero")
        self._max_calls = max_calls
        self._now = now or time.time
        self._calls: deque[float] = deque()

    def try_acquire(self, tool_name: str) -> RateLimitResult:
        del tool_name
        current = self._now()
        self._expire(current)
        if len(self._calls) >= self._max_calls:
            oldest = self._calls[0]
            retry_after = max(1, int((oldest + WINDOW_SECONDS) - current))
            return RateLimitResult(False, 0, retry_after)

        self._calls.append(current)
        remaining = max(0, self._max_calls - len(self._calls))
        return RateLimitResult(True, remaining, 0)

    def _expire(self, current: float) -> None:
        cutoff = current - WINDOW_SECONDS
        while self._calls and self._calls[0] <= cutoff:
            self._calls.popleft()
