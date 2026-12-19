from fastapi.testclient import TestClient

from main import create_app


def test_api_responses_include_security_headers(client: TestClient) -> None:
    resp = client.get("/api/session")
    assert resp.status_code == 401
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "no-referrer"
    assert "geolocation=()" in resp.headers["permissions-policy"]
    assert resp.headers["strict-transport-security"] == "max-age=31536000; includeSubDomains"
    assert resp.headers["cache-control"] == "no-store"


def test_fastapi_docs_endpoints_are_disabled() -> None:
    app = create_app()
    assert app.docs_url is None
    assert app.redoc_url is None
    assert app.openapi_url is None
