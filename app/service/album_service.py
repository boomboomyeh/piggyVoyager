from app.domain.album import Album
from app.domain.photo import Photo
from app.domain.search_query import SearchQuery


class AlbumService:
    """Application entry point for searching photos."""

    def __init__(self, album: Album) -> None:
        self._album = album

    def search(self, query: SearchQuery) -> list[Photo]:
        return self._album.search(query)
