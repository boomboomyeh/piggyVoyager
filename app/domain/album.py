from datetime import UTC, datetime
from uuid import UUID

from app.domain.photo import Photo
from app.domain.search_query import SearchQuery

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


class Album:
    """Aggregate root holding the collection of photos and its search logic."""

    def __init__(self, photos: list[Photo] | None = None) -> None:
        self._photos: dict[UUID, Photo] = {}
        for photo in photos or []:
            self._photos[photo.id] = photo

    def add(self, photo: Photo) -> None:
        self._photos[photo.id] = photo

    def remove(self, photo_id: UUID) -> None:
        self._photos.pop(photo_id, None)

    def get(self, photo_id: UUID) -> Photo | None:
        return self._photos.get(photo_id)

    def all(self) -> list[Photo]:
        """Return photos ordered by taken_at ascending, photos without a time last."""
        return sorted(self._photos.values(), key=self._sort_key)

    def search(self, query: SearchQuery) -> list[Photo]:
        """Return photos matching all non-empty conditions in `query`."""
        results = self.all()
        if query.keyword:
            results = [p for p in results if _matches_keyword(p, query.keyword)]
        if query.location:
            results = [p for p in results if _matches_location(p, query.location)]
        if query.source_format is not None:
            results = [p for p in results if p.source_format == query.source_format]
        if query.start is not None or query.end is not None:
            results = [p for p in results if _in_time_range(p, query)]
        return results

    @staticmethod
    def _sort_key(photo: Photo) -> tuple[bool, datetime]:
        return (photo.taken_at is None, photo.taken_at or _EPOCH)


def _matches_keyword(photo: Photo, keyword: str) -> bool:
    needle = keyword.lower()
    fields = [photo.filename, photo.caption, *photo.tags]
    return any(needle in field.lower() for field in fields)


def _matches_location(photo: Photo, location: str) -> bool:
    if photo.location is None:
        return False
    return location.lower() in photo.location.lower()


def _in_time_range(photo: Photo, query: SearchQuery) -> bool:
    taken = photo.taken_at
    if taken is None:
        return False
    if query.start is not None and taken < query.start:
        return False
    if query.end is not None and taken > query.end:
        return False
    return True
