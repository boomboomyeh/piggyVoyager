from typing import Protocol


class AuthProtocol(Protocol):
    """Contract for password verification and session token signing."""

    def verify_password(self, password: str) -> bool: ...

    def create_session_token(self) -> str: ...

    def verify_session_token(self, token: str) -> bool: ...
