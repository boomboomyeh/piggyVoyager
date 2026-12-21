from datetime import UTC, datetime
from uuid import UUID

from app.domain.geo import GeoPoint
from app.domain.photo import Photo
from app.domain.place import PlaceSummary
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
        """Return photos ordered by upload time (created_at) ascending."""
        return sorted(self._photos.values(), key=self._sort_key)

    def search(self, query: SearchQuery) -> list[Photo]:
        """Return photos matching all non-empty conditions in `query`."""
        results = self.all()
        if query.keyword:
            results = [p for p in results if _matches_keyword(p, query.keyword)]
        if query.location:
            matcher = _matches_exact_location if query.location_exact else _matches_location
            results = [p for p in results if matcher(p, query.location)]
        if query.unplaced:
            results = [p for p in results if not _normalized_location(p.location)]
        if query.source_format is not None:
            results = [p for p in results if p.source_format == query.source_format]
        if query.favorite is not None:
            results = [p for p in results if p.favorite == query.favorite]
        results = [p for p in results if p.hidden == query.hidden]
        if query.start is not None or query.end is not None:
            results = [p for p in results if _in_time_range(p, query)]
        return results

    def place_summaries(self) -> list[PlaceSummary]:
        """Group photos by normalized location and order recent places first."""
        groups: dict[str | None, list[Photo]] = {}
        for photo in self._photos.values():
            if photo.hidden:
                continue
            key = _normalized_location(photo.location)
            groups.setdefault(key, []).append(photo)
        summaries = [_build_place_summary(location, photos) for location, photos in groups.items()]
        summaries.sort(
            key=lambda summary: (
                summary.location is None,
                -(summary.end_at or _latest_created_at(summary.cover)).timestamp(),
                (summary.location or "").lower(),
            )
        )
        return summaries

    @staticmethod
    def _sort_key(photo: Photo) -> datetime:
        return photo.created_at


def _matches_keyword(photo: Photo, keyword: str) -> bool:
    needle = keyword.lower()
    fields = [photo.filename, photo.caption, photo.location or "", *photo.tags]
    return any(needle in field.lower() for field in fields)


def _normalized_location(location: str | None) -> str | None:
    if location is None:
        return None
    stripped = location.strip()
    return stripped or None


def _latest_created_at(photo: Photo | None) -> datetime:
    return photo.created_at if photo is not None else _EPOCH


def _build_place_summary(location: str | None, photos: list[Photo]) -> PlaceSummary:
    created_times = [photo.created_at for photo in photos]
    geo_points = [photo.geo for photo in photos if photo.geo is not None]
    geo = None
    if geo_points:
        geo = GeoPoint(
            latitude=sum(point.latitude for point in geo_points) / len(geo_points),
            longitude=sum(point.longitude for point in geo_points) / len(geo_points),
        )
    ordered = sorted(photos, key=lambda photo: photo.created_at, reverse=True)
    cover = (
        next((photo for photo in ordered if photo.favorite and photo.thumb_key is not None), None)
        or next((photo for photo in ordered if photo.thumb_key is not None), None)
        or next((photo for photo in ordered if photo.favorite), None)
        or ordered[0]
    )
    return PlaceSummary(
        location=location,
        photo_count=len(photos),
        geo=geo,
        start_at=min(created_times),
        end_at=max(created_times),
        cover=cover,
    )


def _matches_location(photo: Photo, location: str) -> bool:
    if photo.location is None:
        return False
    return location.lower() in photo.location.lower()


def _matches_exact_location(photo: Photo, location: str) -> bool:
    photo_location = _normalized_location(photo.location)
    query_location = _normalized_location(location)
    if photo_location is None or query_location is None:
        return False
    return photo_location.lower() == query_location.lower()


def _in_time_range(photo: Photo, query: SearchQuery) -> bool:
    created = photo.created_at
    if query.start is not None and created < query.start:
        return False
    if query.end is not None and created > query.end:
        return False
    return True
