from fastapi.testclient import TestClient


def test_unknown_api_route_returns_unified_404(client: TestClient) -> None:
    resp = client.get("/api/unknown")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


def test_wrong_method_returns_unified_405(client: TestClient) -> None:
    resp = client.post("/api/session")
    assert resp.status_code == 405
    assert resp.json()["error"]["code"] == "method_not_allowed"


def test_unhandled_error_returns_unified_500(client: TestClient) -> None:
    def _boom() -> None:
        raise RuntimeError("boom")

    client.app.add_api_route("/api/boom", _boom)  # type: ignore[union-attr]
    resp = client.get("/api/boom")
    assert resp.status_code == 500
    assert resp.json() == {"error": {"code": "internal_error", "message": "服务器内部错误"}}
