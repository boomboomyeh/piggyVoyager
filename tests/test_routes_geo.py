from fastapi.testclient import TestClient


def _login(client: TestClient) -> None:
    client.post("/api/login", json={"password": "pw"})


def test_geo_endpoints_require_auth(client: TestClient) -> None:
    assert client.post("/api/geo/search", json={"query": "Tokyo"}).status_code == 401
    reverse = client.post("/api/geo/reverse", json={"latitude": 35.0, "longitude": 139.0})
    assert reverse.status_code == 401


def test_geo_search_returns_candidates(client: TestClient) -> None:
    _login(client)
    resp = client.post("/api/geo/search", json={"query": "  Tokyo  "})
    assert resp.status_code == 200
    assert resp.json() == {
        "data": {
            "candidates": [
                {
                    "location": "Tokyo",
                    "geo": {"latitude": 35.6762, "longitude": 139.6503},
                }
            ]
        }
    }


def test_geo_search_rejects_blank_query(client: TestClient) -> None:
    _login(client)
    resp = client.post("/api/geo/search", json={"query": "   "})
    assert resp.status_code == 422


def test_geo_reverse_returns_location(client: TestClient) -> None:
    _login(client)
    resp = client.post("/api/geo/reverse", json={"latitude": 35.6762, "longitude": 139.6503})
    assert resp.status_code == 200
    assert resp.json() == {"data": {"location": "Tokyo"}}


def test_geo_reverse_rejects_out_of_range(client: TestClient) -> None:
    _login(client)
    resp = client.post("/api/geo/reverse", json={"latitude": 91, "longitude": 0})
    assert resp.status_code == 422
