from typing import Protocol


class TotpProtocol(Protocol):
    """Contract for verifying TOTP codes and returning the matched time counter."""

    def verify(self, code: str) -> int | None: ...
