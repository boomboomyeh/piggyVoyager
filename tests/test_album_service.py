from uuid import UUID

from app.domain.album import Album
from app.domain.photo import Photo
from app.domain.search_query import SearchQuery
from app.service.album_service import AlbumService


def _photo() -> Photo:
    return Photo(id=UUID("12345678-1234-5678-1234-567812345678"), r2_key="k", filename="IMG_1.jpg")


def test_search_delegates_to_album() -> None:
    album = Album([_photo()])
    service = AlbumService(album)
    query = SearchQuery(keyword="IMG")
    assert service.search(query) == album.search(query)


def test_list_photos_paginates() -> None:
    photos = [
        Photo(id=UUID(f"12345678-1234-5678-1234-56781234567{i}"), r2_key="k", filename=f"{i}.jpg")
        for i in range(5)
    ]
    service = AlbumService(Album(photos))
    page = service.list_photos(SearchQuery(), limit=2, offset=1)
    assert len(page) == 2
    assert service.count_photos(SearchQuery()) == 5


def test_count_photos_applies_query_filters() -> None:
    photos = [
        Photo(
            id=UUID("12345678-1234-5678-1234-567812345678"),
            r2_key="k1",
            filename="tokyo.jpg",
            location="Tokyo",
        ),
        Photo(
            id=UUID("12345678-1234-5678-1234-567812345679"),
            r2_key="k2",
            filename="kyoto.jpg",
            location="Kyoto",
        ),
        Photo(
            id=UUID("12345678-1234-5678-1234-567812345680"),
            r2_key="k3",
            filename="tokyo-2.jpg",
            location="Tokyo",
        ),
    ]
    service = AlbumService(Album(photos))
    assert service.count_photos(SearchQuery(location="tokyo")) == 2
    assert service.count_photos(SearchQuery(keyword="kyoto")) == 1
    assert service.count_photos(SearchQuery(location="nowhere")) == 0
