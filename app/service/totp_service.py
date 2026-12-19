from app.service.protocols.totp import TotpProtocol


class TotpService:
    """Application service for TOTP verification with in-memory replay protection."""

    def __init__(self, totp: TotpProtocol) -> None:
        self._totp = totp
        self._last_used_counter: int | None = None

    def verify(self, code: str) -> bool:
        """Verify a TOTP code and reject reused time steps."""
        counter = self._totp.verify(code)
        if counter is None:
            return False
        if self._last_used_counter is not None and counter <= self._last_used_counter:
            return False
        self._last_used_counter = counter
        return True
