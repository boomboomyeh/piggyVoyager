import pyotp
import pytest

from app.infrastructure.cookie_auth import CookieAuth
from app.infrastructure.pyotp_totp import PyotpTotp
from app.service.auth_service import (
    AuthService,
    PendingChallengeError,
    TotpVerificationError,
)
from app.service.totp_service import TotpService

_SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


def _service() -> AuthService:
    return AuthService(CookieAuth("correct-password", "secret", 3600))


def _totp_service(clock: float = 1000.0) -> tuple[AuthService, str]:
    code = pyotp.TOTP(_SECRET).at(clock)
    service = AuthService(
        CookieAuth("correct-password", "secret", 3600),
        TotpService(PyotpTotp(_SECRET, clock=lambda: clock)),
    )
    return service, code


def test_login_returns_session_without_totp() -> None:
    result = _service().login("correct-password")
    assert result is not None
    assert result.requires_totp is False
    assert result.session_token is not None
    assert result.pending_token is None


def test_login_returns_none_for_wrong_password() -> None:
    assert _service().login("wrong") is None


def test_verify_token_accepts_issued_token() -> None:
    result = _service().login("correct-password")
    assert result is not None and result.session_token is not None
    assert _service().verify_token(result.session_token) is True


def test_verify_token_rejects_garbage() -> None:
    assert _service().verify_token("garbage") is False


def test_login_with_totp_returns_pending_challenge() -> None:
    service, _ = _totp_service()
    result = service.login("correct-password")
    assert result is not None
    assert result.requires_totp is True
    assert result.pending_token is not None
    assert result.session_token is None
    assert service.verify_token(result.pending_token) is False


def test_complete_totp_login_returns_session() -> None:
    service, code = _totp_service()
    result = service.login("correct-password")
    assert result is not None and result.pending_token is not None
    session = service.complete_totp_login(result.pending_token, code)
    assert service.verify_token(session) is True


def test_complete_totp_login_rejects_wrong_code_and_replay() -> None:
    service, code = _totp_service()
    result = service.login("correct-password")
    assert result is not None and result.pending_token is not None
    with pytest.raises(TotpVerificationError):
        service.complete_totp_login(result.pending_token, "000000")
    service.complete_totp_login(result.pending_token, code)
    replay = service.login("correct-password")
    assert replay is not None and replay.pending_token is not None
    with pytest.raises(TotpVerificationError):
        service.complete_totp_login(replay.pending_token, code)


def test_complete_totp_login_rejects_invalid_pending_token() -> None:
    service, code = _totp_service()
    with pytest.raises(PendingChallengeError):
        service.complete_totp_login("garbage", code)
