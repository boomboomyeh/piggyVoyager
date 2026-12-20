import time
from collections.abc import Callable

import pyotp

_TOTP_INTERVAL_SECONDS = 30
_TOTP_WINDOW_STEPS = 1


class PyotpTotp:
    """TotpProtocol implementation backed by pyotp (RFC 6238)."""

    def __init__(
        self,
        secret: str,
        *,
        clock: Callable[[], float] = time.time,
        interval_seconds: int = _TOTP_INTERVAL_SECONDS,
        window_steps: int = _TOTP_WINDOW_STEPS,
    ) -> None:
        normalized = secret.strip().replace(" ", "")
        self._totp = pyotp.TOTP(normalized, interval=interval_seconds)
        self._clock = clock
        self._interval = interval_seconds
        self._window = window_steps

    def verify(self, code: str) -> int | None:
        normalized = code.strip()
        if len(normalized) != 6 or not normalized.isdigit():
            return None
        current_counter = int(self._clock() // self._interval)
        for offset in range(-self._window, self._window + 1):
            counter = current_counter + offset
            code_time = counter * self._interval
            if self._totp.verify(normalized, for_time=code_time, valid_window=0):
                return counter
        return None
