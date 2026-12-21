from app.domain.album import Album
from app.domain.photo import Photo
from app.domain.place import PlaceSummary
from app.domain.search_query import SearchQuery


class AlbumService:
    """Application entry point for searching and listing photos."""

    def __init__(self, album: Album) -> None:
        self._album = album

    def search(self, query: SearchQuery) -> list[Photo]:
        return self._album.search(query)

    def count_photos(self, query: SearchQuery) -> int:
        """Return the total number of photos matching the query."""
        return len(self._album.search(query))

    def list_photos(
        self,
        query: SearchQuery,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Photo]:
        """Return a page of photos matching the query."""
        return self._album.search(query)[offset : offset + limit]

    def list_places(self) -> list[PlaceSummary]:
        """Return location-grouped summaries for the travel footprint view."""
        return self._album.place_summaries()
