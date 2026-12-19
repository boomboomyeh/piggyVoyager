import math
import time
from collections.abc import Callable


class LoginRateLimiter:
    """In-memory sliding-window limiter for failed login attempts."""

    def __init__(
        self,
        max_attempts: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = {}

    def retry_after(self, key: str) -> int:
        """Return seconds until the key is unblocked, or 0 when not blocked."""
        attempts = self._recent_attempts(key)
        if len(attempts) < self._max_attempts:
            return 0
        wait = self._window_seconds - (self._clock() - attempts[0])
        return max(1, math.ceil(wait))

    def record_failure(self, key: str) -> None:
        """Record one failed attempt for the key."""
        now = self._clock()
        attempts = [
            stamp for stamp in self._failures.get(key, []) if now - stamp < self._window_seconds
        ]
        attempts.append(now)
        self._failures[key] = attempts
        if len(self._failures) > 1000:
            self._prune_expired(now)

    def reset(self, key: str) -> None:
        """Clear failed attempts after a successful login."""
        self._failures.pop(key, None)

    def _recent_attempts(self, key: str) -> list[float]:
        now = self._clock()
        attempts = [
            stamp for stamp in self._failures.get(key, []) if now - stamp < self._window_seconds
        ]
        if attempts:
            self._failures[key] = attempts
        else:
            self._failures.pop(key, None)
        return attempts

    def _prune_expired(self, now: float) -> None:
        cutoff = now - self._window_seconds
        self._failures = {
            key: [stamp for stamp in stamps if stamp >= cutoff]
            for key, stamps in self._failures.items()
            if any(stamp >= cutoff for stamp in stamps)
        }
