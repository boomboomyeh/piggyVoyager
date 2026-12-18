from app.infrastructure.cookie_auth import CookieAuth
from app.service.auth_service import AuthService


def _service() -> AuthService:
    return AuthService(CookieAuth("correct-password", "secret", 3600))


def test_login_returns_token_for_correct_password() -> None:
    assert _service().login("correct-password") is not None


def test_login_returns_none_for_wrong_password() -> None:
    assert _service().login("wrong") is None


def test_verify_token_accepts_issued_token() -> None:
    service = _service()
    token = service.login("correct-password")
    assert token is not None
    assert service.verify_token(token) is True


def test_verify_token_rejects_garbage() -> None:
    assert _service().verify_token("garbage") is False
