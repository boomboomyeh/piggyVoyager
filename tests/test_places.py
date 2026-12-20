from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from app.domain.album import Album
from app.domain.geo import GeoPoint
from app.domain.photo import Photo
from tests.helpers import make_image_bytes


def _login(client: TestClient) -> None:
    client.post("/api/login", json={"password": "pw"})


def _photo(
    *,
    location: str | None,
    latitude: float | None = None,
    longitude: float | None = None,
    created_at: datetime | None = None,
    thumb_key: str | None = None,
) -> Photo:
    geo = (
        GeoPoint(latitude=latitude, longitude=longitude)
        if latitude is not None and longitude is not None
        else None
    )
    return Photo(
        id=uuid4(),
        r2_key="photos/2024/08/a.jpg",
        filename="a.jpg",
        location=location,
        geo=geo,
        created_at=created_at or datetime(2024, 8, 1, tzinfo=UTC),
        thumb_key=thumb_key,
    )


def test_album_place_summaries_group_and_sort_places() -> None:
    recent = datetime(2024, 9, 1, tzinfo=UTC)
    older = datetime(2024, 8, 1, tzinfo=UTC)
    album = Album(
        [
            _photo(
                location="Tokyo",
                latitude=35.0,
                longitude=139.0,
                created_at=older,
                thumb_key="a.thumb.webp",
            ),
            _photo(location=" Tokyo ", latitude=36.0, longitude=140.0, created_at=recent),
            _photo(location="Kyoto", latitude=35.0, longitude=135.0, created_at=older),
            _photo(location=None, created_at=recent),
            _photo(location="   "),
        ]
    )

    places = album.place_summaries()

    assert [place.location for place in places] == ["Tokyo", "Kyoto", None]
    tokyo = places[0]
    assert tokyo.photo_count == 2
    assert tokyo.start_at == older
    assert tokyo.end_at == recent
    assert tokyo.geo == GeoPoint(latitude=35.5, longitude=139.5)
    assert tokyo.cover is not None
    assert tokyo.cover.thumb_key == "a.thumb.webp"
    assert places[2].photo_count == 2
    assert places[2].cover is not None
    assert places[2].geo is None


def test_album_place_summaries_empty_album() -> None:
    assert Album().place_summaries() == []


def test_places_endpoint_requires_auth(client: TestClient) -> None:
    assert client.get("/api/places").status_code == 401


def test_places_endpoint_returns_groups(client: TestClient) -> None:
    _login(client)
    for i, location in enumerate(["Tokyo", "Tokyo", None]):
        data = {"location": location} if location is not None else {}
        client.post(
            "/api/photos",
            files={"file": (f"{i}.jpg", make_image_bytes(), "image/jpeg")},
            data=data,
        )

    resp = client.get("/api/places")
    assert resp.status_code == 200
    places = resp.json()["data"]["places"]
    assert len(places) == 2
    assert places[0]["location"] == "Tokyo"
    assert places[0]["photo_count"] == 2
    assert places[0]["cover_photo_id"] is not None
    assert places[0]["cover_thumb_url"] is None
    assert places[1]["location"] is None
    assert places[1]["photo_count"] == 1


def test_keyword_search_matches_location_and_unplaced_filter(client: TestClient) -> None:
    _login(client)
    client.post(
        "/api/photos",
        files={"file": ("a.jpg", make_image_bytes(), "image/jpeg")},
        data={"location": "Tokyo"},
    )
    client.post(
        "/api/photos",
        files={"file": ("b.jpg", make_image_bytes(), "image/jpeg")},
    )

    by_location_keyword = client.get("/api/photos", params={"keyword": "tokyo"}).json()["data"]
    assert len(by_location_keyword) == 1
    assert by_location_keyword[0]["location"] == "Tokyo"

    unplaced = client.get("/api/photos", params={"unplaced": "true"}).json()["data"]
    assert len(unplaced) == 1
    assert unplaced[0]["location"] is None
