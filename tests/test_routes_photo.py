from fastapi.testclient import TestClient


def _login(client: TestClient) -> None:
    client.post("/api/login", json={"password": "pw"})


def test_list_photos_requires_auth(client: TestClient) -> None:
    assert client.get("/api/photos").status_code == 401


def test_upload_then_list(client: TestClient) -> None:
    _login(client)
    resp = client.post(
        "/api/photos",
        files={"file": ("a.jpg", b"imgdata", "image/jpeg")},
        data={"location": "Tokyo", "tags": "trip,food", "caption": "ramen"},
    )
    assert resp.status_code == 201
    photo = resp.json()["data"]
    assert photo["location"] == "Tokyo"
    assert photo["tags"] == ["trip", "food"]

    listing = client.get("/api/photos").json()["data"]
    assert len(listing) == 1
    assert listing[0]["id"] == photo["id"]


def test_search_filters_by_keyword(client: TestClient) -> None:
    _login(client)
    client.post(
        "/api/photos",
        files={"file": ("a.jpg", b"imgdata", "image/jpeg")},
        data={"caption": "ramen in Tokyo"},
    )
    client.post(
        "/api/photos",
        files={"file": ("b.jpg", b"imgdata", "image/jpeg")},
        data={"caption": "beach day"},
    )
    results = client.get("/api/photos", params={"keyword": "ramen"}).json()["data"]
    assert len(results) == 1
    assert results[0]["caption"] == "ramen in Tokyo"


def test_get_photo_content(client: TestClient) -> None:
    _login(client)
    upload = client.post("/api/photos", files={"file": ("a.jpg", b"imgdata", "image/jpeg")})
    photo_id = upload.json()["data"]["id"]
    resp = client.get(f"/api/photos/{photo_id}/content")
    assert resp.status_code == 200
    assert resp.content == b"imgdata"
    assert resp.headers["content-type"] == "image/jpeg"


def test_get_missing_photo_returns_404(client: TestClient) -> None:
    _login(client)
    resp = client.get("/api/photos/12345678-1234-5678-1234-567812345678")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"
