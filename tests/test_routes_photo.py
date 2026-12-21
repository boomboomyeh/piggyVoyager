import io
import zipfile
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from tests.helpers import make_image_bytes


def _login(client: TestClient) -> None:
    client.post("/api/login", json={"password": "pw"})


def test_list_photos_requires_auth(client: TestClient) -> None:
    assert client.get("/api/photos").status_code == 401


def test_upload_then_list(client: TestClient) -> None:
    _login(client)
    resp = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
        data={"location": "Tokyo", "tags": "trip,food", "caption": "ramen"},
    )
    assert resp.status_code == 201
    photo = resp.json()["data"]
    assert photo["location"] == "Tokyo"
    assert photo["tags"] == ["trip", "food"]
    assert photo["processing_status"] == "pending"

    listing = client.get("/api/photos").json()["data"]
    assert len(listing) == 1
    assert listing[0]["id"] == photo["id"]


def test_upload_rejects_unsupported_format(client: TestClient) -> None:
    _login(client)
    resp = client.post(
        "/api/photos",
        files={"file": ("a.jpg", b"not an image", "image/jpeg")},
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"


def test_search_filters_by_keyword(client: TestClient) -> None:
    _login(client)
    client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
        data={"caption": "ramen in Tokyo"},
    )
    client.post(
        "/api/photos",
        files={"file": ("b.jpg", make_image_bytes(), "image/jpeg")},
        data={"caption": "beach day"},
    )
    results = client.get("/api/photos", params={"keyword": "ramen"}).json()["data"]
    assert len(results) == 1
    assert results[0]["caption"] == "ramen in Tokyo"


def test_get_photo_content(client: TestClient) -> None:
    _login(client)
    image = make_image_bytes()
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", image, "image/jpeg")},
    )
    photo_id = upload.json()["data"]["id"]
    resp = client.get(f"/api/photos/{photo_id}/content")
    assert resp.status_code == 200
    assert resp.content == image
    assert resp.headers["content-type"] == "image/jpeg"


def test_get_missing_photo_returns_404(client: TestClient) -> None:
    _login(client)
    resp = client.get("/api/photos/12345678-1234-5678-1234-567812345678")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


def test_list_photos_rejects_naive_start(client: TestClient) -> None:
    _login(client)
    resp = client.get("/api/photos", params={"start": "2024-08-01T00:00:00"})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"


def test_upload_and_search_location_and_created_at_range(client: TestClient) -> None:
    _login(client)
    before = datetime.now(UTC) - timedelta(minutes=1)
    client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
        data={"location": "Tokyo", "caption": "ramen"},
    )
    client.post(
        "/api/photos",
        files={"file": ("b.jpg", make_image_bytes(), "image/jpeg")},
        data={"location": "Kyoto"},
    )
    after = datetime.now(UTC) + timedelta(minutes=1)
    by_location = client.get("/api/photos", params={"location": "tokyo"}).json()["data"]
    assert len(by_location) == 1
    assert by_location[0]["location"] == "Tokyo"
    by_range = client.get(
        "/api/photos",
        params={"start": before.isoformat(), "end": after.isoformat()},
    ).json()["data"]
    assert len(by_range) == 2
    old_range = client.get(
        "/api/photos",
        params={"start": "2024-01-01T00:00:00Z", "end": "2024-01-31T23:59:59Z"},
    ).json()["data"]
    assert old_range == []


def test_list_photos_supports_limit_and_offset(client: TestClient) -> None:
    _login(client)
    for i in range(3):
        client.post(
            "/api/photos",
            files={"file": (f"{i}.jpg", make_image_bytes(), "image/jpeg")},
            data={"caption": f"photo {i}"},
        )
    response = client.get("/api/photos", params={"limit": 2, "offset": 1})
    assert response.headers["x-total-count"] == "3"
    page = response.json()["data"]
    assert len(page) == 2


def test_list_photos_returns_filtered_total_header(client: TestClient) -> None:
    _login(client)
    for name, location in (("a.jpg", "Tokyo"), ("b.jpg", "Tokyo"), ("c.jpg", "Kyoto")):
        client.post(
            "/api/photos",
            files={"file": (name, make_image_bytes(), "image/jpeg")},
            data={"location": location},
        )

    response = client.get("/api/photos", params={"location": "Tokyo", "limit": 1, "offset": 0})
    assert response.headers["x-total-count"] == "2"
    assert len(response.json()["data"]) == 1

    empty = client.get("/api/photos", params={"location": "nowhere"})
    assert empty.headers["x-total-count"] == "0"
    assert empty.json()["data"] == []


def test_list_photos_supports_exact_location_filter(client: TestClient) -> None:
    _login(client)
    for name, location in (("a.jpg", "Tokyo"), ("b.jpg", "Tokyo Tower")):
        client.post(
            "/api/photos",
            files={"file": (name, make_image_bytes(), "image/jpeg")},
            data={"location": location},
        )

    exact = client.get(
        "/api/photos",
        params={"location": "tokyo", "location_exact": "true"},
    )
    assert exact.headers["x-total-count"] == "1"
    assert [photo["location"] for photo in exact.json()["data"]] == ["Tokyo"]

    substring = client.get("/api/photos", params={"location": "tokyo"})
    assert substring.headers["x-total-count"] == "2"


def test_batch_upload_returns_partial_results(client: TestClient) -> None:
    _login(client)
    resp = client.post(
        "/api/photos/batch",
        files=[
            ("files", ("a.jpg", make_image_bytes(), "image/jpeg")),
            ("files", ("b.png", make_image_bytes("PNG"), "image/png")),
            ("files", ("bad.txt", b"not an image", "text/plain")),
        ],
        data={"location": "Tokyo", "tags": "trip, food", "caption": "batch"},
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert len(data["photos"]) == 2
    assert len(data["errors"]) == 1
    assert data["errors"][0]["filename"] == "bad.txt"
    assert data["errors"][0]["code"] == "validation_error"
    assert all(photo["location"] == "Tokyo" for photo in data["photos"])
    assert all(photo["tags"] == ["trip", "food"] for photo in data["photos"])

    listing = client.get("/api/photos").json()["data"]
    assert len(listing) == 2


def test_delete_photo(client: TestClient) -> None:
    _login(client)
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
    )
    photo_id = upload.json()["data"]["id"]
    resp = client.delete(f"/api/photos/{photo_id}")
    assert resp.status_code == 200
    assert resp.json() == {"data": {"deleted": True}}
    assert client.get(f"/api/photos/{photo_id}").status_code == 404
    assert client.get("/api/photos").json()["data"] == []
    assert client.delete(f"/api/photos/{photo_id}").status_code == 404


def test_batch_delete_photo(client: TestClient) -> None:
    _login(client)
    ids = []
    for i in range(2):
        upload = client.post(
            "/api/photos",
            files={"file": (f"{i}.jpg", make_image_bytes(), "image/jpeg")},
        )
        ids.append(upload.json()["data"]["id"])
    missing_id = "12345678-1234-5678-1234-567812345678"
    resp = client.post("/api/photos/batch-delete", json={"ids": [*ids, missing_id]})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert sorted(data["deleted"]) == sorted(ids)
    assert data["missing"] == [missing_id]
    assert client.get("/api/photos").json()["data"] == []


def test_batch_download_returns_zip(client: TestClient) -> None:
    _login(client)
    first = make_image_bytes(color=(10, 20, 30))
    second = make_image_bytes("PNG", color=(40, 50, 60))
    ids = []
    for name, image, mime in (("same.jpg", first, "image/jpeg"), ("same.png", second, "image/png")):
        resp = client.post("/api/photos", files={"file": (name, image, mime)})
        ids.append(resp.json()["data"]["id"])

    resp = client.post("/api/photos/download", json={"ids": ids, "format": "original"})
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resp.content)) as archive:
        names = archive.namelist()
        assert sorted(names) == ["same.jpg", "same.png"]
        assert archive.read("same.jpg") == first
        assert archive.read("same.png") == second

    fallback = client.post("/api/photos/download", json={"ids": ids, "format": "webp"})
    assert fallback.status_code == 200
    with zipfile.ZipFile(io.BytesIO(fallback.content)) as archive:
        assert sorted(archive.namelist()) == ["same.jpg", "same.png"]


def test_batch_download_unknown_ids_returns_404(client: TestClient) -> None:
    _login(client)
    resp = client.post(
        "/api/photos/download",
        json={"ids": ["12345678-1234-5678-1234-567812345678"], "format": "original"},
    )
    assert resp.status_code == 404


def test_presign_endpoint_returns_targets_and_errors(client: TestClient) -> None:
    _login(client)
    resp = client.post(
        "/api/photos/presign",
        json={
            "files": [
                {"index": 0, "filename": "a.jpg", "size": 123},
                {"index": 1, "filename": "bad.gif", "size": 5},
            ]
        },
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data["items"]) == 1
    item = data["items"][0]
    assert item["index"] == 0
    assert item["key"].endswith(".jpg")
    assert item["headers"] == {"Content-Type": "image/jpeg"}
    assert len(data["errors"]) == 1
    assert data["errors"][0]["code"] == "validation_error"


def test_confirm_endpoint_reports_missing_object(client: TestClient) -> None:
    _login(client)
    photo_id = "12345678-1234-5678-1234-567812345678"
    resp = client.post(
        "/api/photos/confirm",
        json={
            "items": [
                {
                    "photo_id": photo_id,
                    "key": f"photos/2024/08/{photo_id}.jpg",
                    "filename": "a.jpg",
                }
            ]
        },
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["photos"] == []
    assert len(data["errors"]) == 1
    assert data["errors"][0]["code"] == "validation_error"


def test_list_photos_filters_by_source_format(client: TestClient) -> None:
    _login(client)
    client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes("JPEG"), "image/jpeg")},
    )
    client.post(
        "/api/photos",
        files={"file": ("b.png", make_image_bytes("PNG"), "image/png")},
    )
    png_only = client.get("/api/photos", params={"format": "png"}).json()["data"]
    assert len(png_only) == 1
    assert png_only[0]["filename"] == "b.png"
    assert png_only[0]["source_format"] == "png"
    assert "thumb_url" in png_only[0]
    assert "display_url" in png_only[0]
    assert client.get("/api/photos", params={"format": "cr2"}).json()["data"] == []
    assert client.get("/api/photos", params={"format": "bmp"}).status_code == 422


def test_patch_photo_location_and_clear(client: TestClient) -> None:
    _login(client)
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
    )
    photo_id = upload.json()["data"]["id"]

    resp = client.patch(
        f"/api/photos/{photo_id}",
        json={
            "location": "  Tokyo  ",
            "geo": {"latitude": 35.6762, "longitude": 139.6503},
            "source": "map",
        },
    )
    assert resp.status_code == 200
    photo = resp.json()["data"]
    assert photo["location"] == "Tokyo"
    assert photo["geo"] == {"latitude": 35.6762, "longitude": 139.6503}
    assert photo["location_source"] == "map"

    unchanged = client.patch(f"/api/photos/{photo_id}", json={})
    assert unchanged.status_code == 200
    assert unchanged.json()["data"]["location"] == "Tokyo"

    cleared = client.patch(
        f"/api/photos/{photo_id}",
        json={"location": None, "geo": None, "source": None},
    )
    assert cleared.status_code == 200
    data = cleared.json()["data"]
    assert data["location"] is None
    assert data["geo"] is None
    assert data["location_source"] is None


def test_patch_photo_info_and_favorite(client: TestClient) -> None:
    _login(client)
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
        data={"location": "Tokyo", "tags": "old", "caption": "old note"},
    )
    photo_id = upload.json()["data"]["id"]

    resp = client.patch(
        f"/api/photos/{photo_id}",
        json={
            "caption": "  海边日落  ",
            "tags": ["Tokyo", " 日落 ", "Tokyo", ""],
            "favorite": True,
        },
    )
    assert resp.status_code == 200
    photo = resp.json()["data"]
    assert photo["caption"] == "海边日落"
    assert photo["tags"] == ["Tokyo", "日落"]
    assert photo["favorite"] is True
    assert photo["location"] == "Tokyo"

    toggled = client.patch(f"/api/photos/{photo_id}", json={"favorite": False})
    assert toggled.status_code == 200
    assert toggled.json()["data"]["favorite"] is False
    assert toggled.json()["data"]["caption"] == "海边日落"

    cleared = client.patch(f"/api/photos/{photo_id}", json={"caption": None, "tags": []})
    assert cleared.status_code == 200
    assert cleared.json()["data"]["caption"] == ""
    assert cleared.json()["data"]["tags"] == []


def test_batch_favorite_and_favorite_filter(client: TestClient) -> None:
    _login(client)
    ids = []
    for i in range(2):
        upload = client.post(
            "/api/photos",
            files={"file": (f"{i}.jpg", make_image_bytes(), "image/jpeg")},
        )
        ids.append(upload.json()["data"]["id"])

    resp = client.patch(
        "/api/photos/batch-favorite",
        json={"ids": [*ids, "12345678-1234-5678-1234-567812345678"], "favorite": True},
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert sorted(data["updated"]) == sorted(ids)
    assert data["missing"] == ["12345678-1234-5678-1234-567812345678"]

    favorite_only = client.get("/api/photos", params={"favorite": "true"}).json()["data"]
    assert sorted(photo["id"] for photo in favorite_only) == sorted(ids)
    assert client.get("/api/photos", params={"favorite": "false"}).json()["data"] == []


def test_batch_patch_photo_metadata(client: TestClient) -> None:
    _login(client)
    ids = []
    for i in range(2):
        upload = client.post(
            "/api/photos",
            files={"file": (f"{i}.jpg", make_image_bytes(), "image/jpeg")},
            data={"location": "Tokyo", "tags": "old", "caption": f"old {i}"},
        )
        ids.append(upload.json()["data"]["id"])
    missing_id = "12345678-1234-5678-1234-567812345678"

    resp = client.patch(
        "/api/photos/batch",
        json={
            "ids": [*ids, missing_id],
            "caption": "  新碎碎念  ",
            "tags": ["开心", " 开心 ", ""],
        },
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert sorted(data["updated"]) == sorted(ids)
    assert data["missing"] == [missing_id]
    listing = client.get("/api/photos").json()["data"]
    assert all(photo["caption"] == "新碎碎念" for photo in listing)
    assert all(photo["tags"] == ["开心"] for photo in listing)
    assert all(photo["location"] == "Tokyo" for photo in listing)

    cleared = client.patch(
        "/api/photos/batch",
        json={"ids": ids, "caption": None, "tags": [], "location": None, "geo": None},
    )
    assert cleared.status_code == 200
    listing = client.get("/api/photos").json()["data"]
    assert all(photo["caption"] == "" for photo in listing)
    assert all(photo["tags"] == [] for photo in listing)
    assert all(photo["location"] is None for photo in listing)
    assert all(photo["location_source"] is None for photo in listing)

    favorite = client.patch(
        "/api/photos/batch",
        json={"ids": ids, "favorite": False},
    )
    assert favorite.status_code == 200
    assert all(photo["favorite"] is False for photo in client.get("/api/photos").json()["data"])


def test_hidden_photo_filters_and_batch_toggle(client: TestClient) -> None:
    _login(client)
    ids = []
    for i in range(2):
        upload = client.post(
            "/api/photos",
            files={"file": (f"{i}.jpg", make_image_bytes(), "image/jpeg")},
            data={"location": "Tokyo"},
        )
        ids.append(upload.json()["data"]["id"])

    hidden = client.patch("/api/photos/batch", json={"ids": [ids[0]], "hidden": True})
    assert hidden.status_code == 200
    assert hidden.json()["data"]["updated"] == [ids[0]]

    visible_list = client.get("/api/photos")
    assert visible_list.headers["x-total-count"] == "1"
    assert [photo["id"] for photo in visible_list.json()["data"]] == [ids[1]]

    hidden_list = client.get("/api/photos", params={"hidden": "true"})
    assert hidden_list.headers["x-total-count"] == "1"
    assert [photo["id"] for photo in hidden_list.json()["data"]] == [ids[0]]

    places = client.get("/api/places").json()["data"]["places"]
    assert places[0]["photo_count"] == 1

    direct = client.get(f"/api/photos/{ids[0]}")
    assert direct.status_code == 200
    assert direct.json()["data"]["hidden"] is True

    restored = client.patch(f"/api/photos/{ids[0]}", json={"hidden": False})
    assert restored.status_code == 200
    assert restored.json()["data"]["hidden"] is False
    assert client.get("/api/photos").headers["x-total-count"] == "2"


def test_batch_patch_photo_metadata_validation(client: TestClient) -> None:
    _login(client)
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
        data={"location": "Tokyo"},
    )
    photo_id = upload.json()["data"]["id"]

    empty = client.patch("/api/photos/batch", json={"ids": [photo_id]})
    assert empty.status_code == 422

    invalid = client.patch(
        "/api/photos/batch",
        json={"ids": [photo_id], "location": "Kyoto"},
    )
    assert invalid.status_code == 422
    assert client.get(f"/api/photos/{photo_id}").json()["data"]["location"] == "Tokyo"


def test_patch_photo_location_requires_source(client: TestClient) -> None:
    _login(client)
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
    )
    photo_id = upload.json()["data"]["id"]

    resp = client.patch(f"/api/photos/{photo_id}", json={"location": "Tokyo"})
    assert resp.status_code == 422
    assert resp.json()["error"]["message"] == "请指定位置来源"


def test_patch_photo_location_rejects_invalid_input(client: TestClient) -> None:
    _login(client)
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
    )
    photo_id = upload.json()["data"]["id"]

    invalid_source = client.patch(
        f"/api/photos/{photo_id}",
        json={"location": "Tokyo", "source": "exif"},
    )
    invalid_geo = client.patch(
        f"/api/photos/{photo_id}",
        json={
            "geo": {"latitude": 91, "longitude": 0},
            "source": "manual",
        },
    )
    assert invalid_source.status_code == 422
    assert invalid_geo.status_code == 422


def test_patch_missing_photo_returns_404(client: TestClient) -> None:
    _login(client)
    resp = client.patch(
        "/api/photos/12345678-1234-5678-1234-567812345678",
        json={"location": "Tokyo", "source": "manual"},
    )
    assert resp.status_code == 404


def test_batch_patch_photo_locations(client: TestClient) -> None:
    _login(client)
    ids = []
    for i in range(2):
        upload = client.post(
            "/api/photos",
            files={"file": (f"{i}.jpg", make_image_bytes(), "image/jpeg")},
        )
        ids.append(upload.json()["data"]["id"])
    missing_id = "12345678-1234-5678-1234-567812345678"
    body = {
        "ids": [*ids, missing_id],
        "location": "Kyoto",
        "geo": {"latitude": 35.0116, "longitude": 135.7681},
        "source": "manual",
    }
    resp = client.patch("/api/photos/batch-location", json=body)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert sorted(data["updated"]) == sorted(ids)
    assert data["missing"] == [missing_id]

    listing = client.get("/api/photos").json()["data"]
    assert all(photo["location"] == "Kyoto" for photo in listing)
    assert all(photo["location_source"] == "manual" for photo in listing)
    assert all(photo["geo"] == {"latitude": 35.0116, "longitude": 135.7681} for photo in listing)

    cleared = client.patch(
        "/api/photos/batch-location",
        json={"ids": ids, "location": None, "geo": None},
    )
    assert cleared.status_code == 200
    listing = client.get("/api/photos").json()["data"]
    assert all(photo["location"] is None for photo in listing)
    assert all(photo["geo"] is None for photo in listing)
    assert all(photo["location_source"] is None for photo in listing)


def test_batch_patch_location_rejects_empty_ids(client: TestClient) -> None:
    _login(client)
    resp = client.patch(
        "/api/photos/batch-location",
        json={"ids": [], "location": "Tokyo", "source": "map"},
    )
    assert resp.status_code == 422


def test_download_links_endpoint(client: TestClient) -> None:
    _login(client)
    upload = client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes("JPEG"), "image/jpeg")},
    )
    photo_id = upload.json()["data"]["id"]
    resp = client.post(
        "/api/photos/download-links",
        json={"ids": [photo_id], "formats": ["original", "webp", "jpeg"]},
    )
    assert resp.status_code == 200
    files = resp.json()["data"]["files"]
    assert len(files) == 1
    assert files[0]["filename"] == "a.jpg"
    assert files[0]["url"].startswith("https://fake-r2.example/")
