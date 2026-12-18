from datetime import UTC, datetime
from uuid import uuid4

from app.domain.album import Album
from app.domain.photo import Photo
from app.domain.search_query import SearchQuery


def _dt(year: int, month: int, day: int) -> datetime:
    return datetime(year, month, day, tzinfo=UTC)


def _photo(
    taken_at: datetime | None = None,
    location: str | None = None,
    tags: list[str] | None = None,
    caption: str = "",
    filename: str = "IMG.jpg",
) -> Photo:
    return Photo(
        id=uuid4(),
        r2_key=f"photos/{uuid4()}.jpg",
        filename=filename,
        taken_at=taken_at,
        location=location,
        tags=tags or [],
        caption=caption,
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


def test_all_sorts_by_taken_at_none_last() -> None:
    older = _photo(taken_at=_dt(2024, 8, 1), filename="old.jpg")
    newer = _photo(taken_at=_dt(2024, 8, 2), filename="new.jpg")
    no_time = _photo(taken_at=None, filename="none.jpg")
    album = Album([newer, no_time, older])
    assert [p.filename for p in album.all()] == ["old.jpg", "new.jpg", "none.jpg"]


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


def test_search_time_range_excludes_photos_without_time() -> None:
    album = Album(
        [
            _photo(taken_at=_dt(2024, 8, 1)),
            _photo(taken_at=_dt(2024, 8, 15)),
            _photo(taken_at=_dt(2024, 9, 1)),
            _photo(taken_at=None),
        ]
    )
    results = album.search(SearchQuery(start=_dt(2024, 8, 1), end=_dt(2024, 8, 31)))
    assert len(results) == 2


def test_search_combines_conditions_with_and() -> None:
    album = Album(
        [
            _photo(taken_at=_dt(2024, 8, 10), location="Tokyo", tags=["ramen"]),
            _photo(taken_at=_dt(2024, 8, 10), location="Kyoto", tags=["ramen"]),
            _photo(taken_at=_dt(2024, 8, 10), location="Tokyo", tags=["sushi"]),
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


def test_empty_album() -> None:
    album = Album()
    assert album.all() == []
    assert album.search(SearchQuery(keyword="x")) == []
