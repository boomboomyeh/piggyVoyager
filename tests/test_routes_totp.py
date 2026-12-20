import pyotp
import pytest
from fastapi.testclient import TestClient

from app.api.deps import COOKIE_NAME, PENDING_COOKIE_NAME
from app.config import Settings
from tests.helpers import make_settings

_SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"


@pytest.fixture
def app_settings() -> Settings:
    return make_settings(totp_secret=_SECRET)


def _current_code() -> str:
    return pyotp.TOTP(_SECRET).now()


def _start_totp_login(client: TestClient) -> None:
    resp = client.post("/api/login", json={"password": "pw"})
    assert resp.status_code == 200
    assert resp.json() == {"data": {"requires_totp": True, "authenticated": False}}


def test_login_requires_totp_before_session(client: TestClient) -> None:
    _start_totp_login(client)
    assert client.cookies.get(PENDING_COOKIE_NAME) is not None
    assert client.cookies.get(COOKIE_NAME) is None
    assert client.get("/api/session").status_code == 401


def test_totp_login_completes_session(client: TestClient) -> None:
    _start_totp_login(client)
    resp = client.post("/api/login/totp", json={"code": _current_code()})
    assert resp.status_code == 200
    assert resp.json() == {"data": {"authenticated": True}}
    assert client.cookies.get(COOKIE_NAME) is not None
    assert client.get("/api/session").status_code == 200


def test_totp_login_rejects_missing_pending_cookie(client: TestClient) -> None:
    resp = client.post("/api/login/totp", json={"code": _current_code()})
    assert resp.status_code == 401
    assert "过期" in resp.json()["error"]["message"]


def test_totp_login_rejects_wrong_code_then_accepts_correct(client: TestClient) -> None:
    _start_totp_login(client)
    code = _current_code()
    wrong = "000000" if code != "000000" else "000001"
    bad = client.post("/api/login/totp", json={"code": wrong})
    assert bad.status_code == 401
    assert bad.json()["error"]["message"] == "验证码错误"
    good = client.post("/api/login/totp", json={"code": code})
    assert good.status_code == 200


def test_totp_login_rate_limits_failed_codes(client: TestClient) -> None:
    _start_totp_login(client)
    code = _current_code()
    wrong = "000000" if code != "000000" else "000001"
    for _ in range(5):
        assert client.post("/api/login/totp", json={"code": wrong}).status_code == 401
    blocked = client.post("/api/login/totp", json={"code": code})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "too_many_requests"


def test_totp_login_rejects_malformed_code(client: TestClient) -> None:
    _start_totp_login(client)
    assert client.post("/api/login/totp", json={"code": "12345"}).status_code == 422
