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
