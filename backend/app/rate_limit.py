"""Per-user limits on AI calls: each one costs money.

Counted by USER, not IP address: behind the Vercel proxy every request comes
from Vercel's addresses, so an IP limit would be one allowance shared by
everyone. The user ID comes from the checked login token, so it can't be faked.

The counts live in this server's memory, which is fine for ONE server: a
redeploy empties them (at worst a fresh allowance), and the OpenAI project's
enforced spending limit is the hard ceiling anyway. With two or more servers
each would count only its own requests - move the counts to the database then.
"""

import math
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.auth import CurrentUser

MINUTE = 60.0
DAY = 24 * 60 * MINUTE
# (how many calls, in how many seconds): a person never logs 10 expenses in a
# minute, but a bug in a loop does; heavy real use is maybe 20 a day.
AI_LIMITS = ((10, MINUTE), (100, DAY))


class RateLimited(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__(f"Rate limited for {retry_after}s")
        self.retry_after = retry_after


class RateLimiter:
    def __init__(
        self,
        limits: tuple[tuple[int, float], ...] = AI_LIMITS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.limits = limits
        self.clock = clock  # tests pass a fake clock instead of waiting a day
        self._calls: dict[int, deque[float]] = defaultdict(deque)  # user -> times
        # Plain `def` routes run in a thread pool: two requests can reach hit()
        # at the same moment, and both must not see "9 calls" and go ahead.
        self._lock = threading.Lock()

    def hit(self, user_id: int) -> None:
        """Count one AI call for this user, or raise RateLimited if that would
        go over a limit. A refused call isn't counted, so retrying while
        blocked doesn't push the wait further away."""
        now = self.clock()
        longest = max(window for _, window in self.limits)
        with self._lock:
            calls = self._calls[user_id]  # oldest first
            while calls and calls[0] <= now - longest:
                calls.popleft()  # too old to matter for any limit

            wait = 0.0
            for limit, window in self.limits:
                in_window = [t for t in calls if t > now - window]
                if len(in_window) >= limit:
                    # One more is allowed once enough of these have aged out:
                    # the moment in_window[-limit] turns `window` seconds old.
                    wait = max(wait, in_window[-limit] + window - now)
            if wait > 0:
                raise RateLimited(math.ceil(wait))
            calls.append(now)


@lru_cache
def get_rate_limiter() -> RateLimiter:
    """One limiter for the whole server (tests swap in a fresh one each)."""
    return RateLimiter()


Limiter = Annotated[RateLimiter, Depends(get_rate_limiter)]


def in_words(seconds: int) -> str:
    if seconds < 2 * 60:
        return f"{seconds} seconds"
    if seconds < 2 * 60 * 60:
        return f"{math.ceil(seconds / 60)} minutes"
    return f"{math.ceil(seconds / 3600)} hours"


def count_ai_call(limiter: RateLimiter, user_id: int) -> None:
    """Count one AI call, or answer 429 Too Many Requests with Retry-After."""
    try:
        limiter.hit(user_id)
    except RateLimited as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"You're going a bit fast - try again in {in_words(e.retry_after)}",
            headers={"Retry-After": str(e.retry_after)},
        ) from e


def limit_ai_calls(user: CurrentUser, limiter: Limiter) -> None:
    """A dependency for routes that ALWAYS call the AI: counts before the route runs."""
    count_ai_call(limiter, user.id)
