from fastapi.testclient import TestClient

from app.api.deps import COOKIE_NAME


def test_login_success_sets_cookie(client: TestClient) -> None:
    resp = client.post("/api/login", json={"password": "pw"})
    assert resp.status_code == 200
    assert resp.json() == {"data": {"authenticated": True}}
    assert resp.cookies.get(COOKIE_NAME) is not None
    set_cookie = resp.headers["set-cookie"]
    assert "Max-Age=604800" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie


def test_login_wrong_password_returns_401(client: TestClient) -> None:
    resp = client.post("/api/login", json={"password": "wrong"})
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthorized"


def test_session_requires_auth(client: TestClient) -> None:
    assert client.get("/api/session").status_code == 401


def test_session_with_valid_cookie(client: TestClient) -> None:
    client.post("/api/login", json={"password": "pw"})
    assert client.get("/api/session").status_code == 200


def test_logout_clears_cookie(client: TestClient) -> None:
    client.post("/api/login", json={"password": "pw"})
    resp = client.post("/api/logout")
    assert resp.status_code == 200
    assert client.get("/api/session").status_code == 401
