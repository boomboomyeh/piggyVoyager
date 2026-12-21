from datetime import UTC, datetime
from uuid import uuid4

from app.domain.album import Album
from app.domain.photo import Photo
from app.domain.search_query import SearchQuery


def _dt(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, tzinfo=UTC)


def _photo(
    created_at: datetime | None = None,
    location: str | None = None,
    tags: list[str] | None = None,
    caption: str = "",
    filename: str = "IMG.jpg",
    favorite: bool = False,
    thumb_key: str | None = None,
) -> Photo:
    return Photo(
        id=uuid4(),
        r2_key=f"photos/{uuid4()}.jpg",
        filename=filename,
        created_at=created_at or _dt(2024, 1, 1),
        location=location,
        tags=tags or [],
        caption=caption,
        favorite=favorite,
        thumb_key=thumb_key,
    )


def test_add_and_get() -> None:
    album = Album()
    photo = _photo()
    album.add(photo)
    assert album.get(photo.id) == photo


def test_get_missing_returns_none() -> None:
    album = Album()
    assert album.get(uuid4()) is None


def test_remove_photo() -> None:
    album = Album()
    photo = _photo()
    album.add(photo)
    album.remove(photo.id)
    assert album.get(photo.id) is None


def test_all_sorts_by_created_at() -> None:
    older = _photo(created_at=_dt(2024, 8, 1), filename="old.jpg")
    newer = _photo(created_at=_dt(2024, 8, 2), filename="new.jpg")
    album = Album([newer, older])
    assert [p.filename for p in album.all()] == ["old.jpg", "new.jpg"]


def test_search_keyword_matches_multiple_fields() -> None:
    album = Album(
        [
            _photo(filename="Tokyo-trip.jpg"),
            _photo(tags=["Tokyo"]),
            _photo(caption="we loved Tokyo"),
            _photo(filename="other.jpg"),
        ]
    )
    assert len(album.search(SearchQuery(keyword="tokyo"))) == 3


def test_search_location_excludes_none() -> None:
    album = Album(
        [
            _photo(location="Tokyo"),
            _photo(location="Kyoto"),
            _photo(location=None),
        ]
    )
    results = album.search(SearchQuery(location="to"))
    assert [p.location for p in results] == ["Tokyo", "Kyoto"]


def test_search_location_exact_matches_normalized_location() -> None:
    album = Album(
        [
            _photo(location="Tokyo"),
            _photo(location="Tokyo Tower"),
            _photo(location=" tokyo "),
            _photo(location=None),
        ]
    )
    results = album.search(SearchQuery(location="Tokyo", location_exact=True))
    assert [photo.location for photo in results] == ["Tokyo", " tokyo "]
    substring = album.search(SearchQuery(location="Tokyo"))
    assert len(substring) == 3


def test_hidden_photos_excluded_from_default_search_and_places() -> None:
    visible = _photo(location="Tokyo", filename="visible.jpg")
    hidden = _photo(location="Tokyo", filename="hidden.jpg").model_copy(update={"hidden": True})
    album = Album([visible, hidden])
    assert [photo.filename for photo in album.search(SearchQuery())] == ["visible.jpg"]
    assert [photo.filename for photo in album.search(SearchQuery(hidden=True))] == ["hidden.jpg"]
    places = album.place_summaries()
    assert len(places) == 1
    assert places[0].photo_count == 1
    assert places[0].cover is not None
    assert places[0].cover.filename == "visible.jpg"


def test_search_time_range_uses_created_at() -> None:
    album = Album(
        [
            _photo(created_at=_dt(2024, 8, 1)),
            _photo(created_at=_dt(2024, 8, 15)),
            _photo(created_at=_dt(2024, 9, 1)),
        ]
    )
    results = album.search(SearchQuery(start=_dt(2024, 8, 1), end=_dt(2024, 8, 31)))
    assert len(results) == 2


def test_search_combines_conditions_with_and() -> None:
    album = Album(
        [
            _photo(created_at=_dt(2024, 8, 10), location="Tokyo", tags=["ramen"]),
            _photo(created_at=_dt(2024, 8, 10), location="Kyoto", tags=["ramen"]),
            _photo(created_at=_dt(2024, 8, 10), location="Tokyo", tags=["sushi"]),
        ]
    )
    results = album.search(
        SearchQuery(location="tokyo", keyword="ramen", start=_dt(2024, 8, 1), end=_dt(2024, 8, 31))
    )
    assert len(results) == 1
    assert results[0].location == "Tokyo"


def test_search_empty_query_returns_all() -> None:
    album = Album([_photo(), _photo(), _photo()])
    assert len(album.search(SearchQuery())) == 3


def test_search_filters_favorites() -> None:
    album = Album(
        [
            _photo(filename="normal.jpg"),
            _photo(filename="liked.jpg", favorite=True),
        ]
    )
    assert [photo.filename for photo in album.search(SearchQuery(favorite=True))] == ["liked.jpg"]
    assert [photo.filename for photo in album.search(SearchQuery(favorite=False))] == ["normal.jpg"]


def test_place_cover_prefers_favorite_photo_with_thumbnail() -> None:
    older_favorite = _photo(
        created_at=_dt(2024, 8, 1),
        location="Tokyo",
        favorite=True,
        thumb_key="favorite.thumb.webp",
        filename="favorite.jpg",
    )
    newer_normal = _photo(
        created_at=_dt(2024, 8, 2),
        location="Tokyo",
        thumb_key="normal.thumb.webp",
        filename="normal.jpg",
    )
    summary = Album([older_favorite, newer_normal]).place_summaries()[0]
    assert summary.cover is not None
    assert summary.cover.filename == "favorite.jpg"


def test_empty_album() -> None:
    album = Album()
    assert album.all() == []
    assert album.search(SearchQuery(keyword="x")) == []
