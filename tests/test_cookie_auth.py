from app.infrastructure.cookie_auth import CookieAuth


def _auth(max_age_seconds: int = 3600) -> CookieAuth:
    return CookieAuth(
        auth_password="correct-password",
        session_secret_key="secret",
        max_age_seconds=max_age_seconds,
    )


def test_verify_password_accepts_correct() -> None:
    assert _auth().verify_password("correct-password") is True


def test_verify_password_rejects_incorrect() -> None:
    assert _auth().verify_password("wrong") is False


def test_session_token_round_trip() -> None:
    auth = _auth()
    token = auth.create_session_token()
    assert auth.verify_session_token(token) is True


def test_verify_session_token_rejects_garbage() -> None:
    assert _auth().verify_session_token("garbage") is False


def test_verify_session_token_rejects_token_from_other_secret() -> None:
    token = CookieAuth("correct-password", "other-secret", 3600).create_session_token()
    assert _auth().verify_session_token(token) is False


def test_verify_session_token_rejects_expired_token() -> None:
    token = _auth().create_session_token()
    assert _auth(max_age_seconds=-1).verify_session_token(token) is False
