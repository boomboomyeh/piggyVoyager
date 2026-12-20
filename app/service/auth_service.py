from dataclasses import dataclass

from app.service.protocols.auth import AuthProtocol
from app.service.totp_service import TotpService


@dataclass(frozen=True)
class LoginResult:
    """Result of password verification: either a session or a pending TOTP challenge."""

    session_token: str | None = None
    pending_token: str | None = None
    requires_totp: bool = False


class PendingChallengeError(ValueError):
    """Raised when the short-lived TOTP challenge is missing or expired."""


class TotpVerificationError(ValueError):
    """Raised when the submitted TOTP code is invalid."""


class AuthService:
    """Application entry point for login and session verification."""

    def __init__(self, auth: AuthProtocol, totp: TotpService | None = None) -> None:
        self._auth = auth
        self._totp = totp

    def login(self, password: str) -> LoginResult | None:
        """Verify the password and either issue a session or start the TOTP challenge."""
        if not self._auth.verify_password(password):
            return None
        if self._totp is None:
            return LoginResult(session_token=self._auth.create_session_token())
        return LoginResult(
            pending_token=self._auth.create_pending_token(),
            requires_totp=True,
        )

    def complete_totp_login(self, pending_token: str, code: str) -> str:
        """Verify the pending challenge and TOTP code, then issue a session token."""
        if not self._auth.verify_pending_token(pending_token):
            raise PendingChallengeError("验证已过期，请重新登录")
        if self._totp is None or not self._totp.verify(code):
            raise TotpVerificationError("验证码错误")
        return self._auth.create_session_token()

    def verify_token(self, token: str) -> bool:
        return self._auth.verify_session_token(token)
