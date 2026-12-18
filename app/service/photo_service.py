import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from app.domain.album import Album
from app.domain.photo import Photo
from app.service.protocols.metadata_repository import MetadataRepositoryProtocol
from app.service.protocols.photo_storage import PhotoStorageProtocol


class PhotoService:
    """Orchestrates photo upload and retrieval across storage and the metadata index."""

    def __init__(
        self,
        album: Album,
        storage: PhotoStorageProtocol,
        repository: MetadataRepositoryProtocol,
        lock: asyncio.Lock,
    ) -> None:
        self._album = album
        self._storage = storage
        self._repository = repository
        self._lock = lock

    async def upload(
        self,
        content: bytes,
        filename: str,
        content_type: str,
        taken_at: datetime | None = None,
        location: str | None = None,
        tags: list[str] | None = None,
        caption: str = "",
    ) -> Photo:
        """Store a photo binary in R2 and append its metadata to the index."""
        photo_id = uuid4()
        r2_key = _build_r2_key(photo_id, filename, taken_at)
        await self._storage.put_photo(r2_key, content, content_type)
        photo = Photo(
            id=photo_id,
            r2_key=r2_key,
            filename=filename,
            taken_at=taken_at,
            location=location,
            tags=tags or [],
            caption=caption,
        )
        async with self._lock:
            self._album.add(photo)
            await self._repository.save(self._album)
        return photo

    def get(self, photo_id: UUID) -> Photo | None:
        return self._album.get(photo_id)

    async def get_content(self, photo_id: UUID) -> tuple[AsyncIterator[bytes], str] | None:
        photo = self._album.get(photo_id)
        if photo is None:
            return None
        return await self._storage.get_photo(photo.r2_key)


def _build_r2_key(photo_id: UUID, filename: str, taken_at: datetime | None) -> str:
    timestamp = taken_at or datetime.now(UTC)
    ext = Path(filename).suffix or ".jpg"
    return f"photos/{timestamp.year:04d}/{timestamp.month:02d}/{photo_id}{ext}"
