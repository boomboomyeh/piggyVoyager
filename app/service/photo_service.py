import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.config import Settings
from app.domain.album import Album
from app.domain.image_format import ImageFormat, validate_upload
from app.domain.photo import Photo
from app.service.photo_archive import ArchiveEntry, plan_archive_entries, stream_zip
from app.service.protocols.metadata_repository import MetadataRepositoryProtocol
from app.service.protocols.photo_storage import PhotoStorageProtocol

logger = logging.getLogger(__name__)

_KEY_FIELDS = {
    "original": "r2_key",
    "webp": "webp_key",
    "jpeg": "jpeg_key",
}


class PhotoService:
    """Orchestrates photo upload, retrieval, conversion enqueue and deletion."""

    def __init__(
        self,
        album: Album,
        storage: PhotoStorageProtocol,
        repository: MetadataRepositoryProtocol,
        lock: asyncio.Lock,
        settings: Settings,
        conversion_scheduler: Callable[[UUID], None] | None = None,
    ) -> None:
        self._album = album
        self._storage = storage
        self._repository = repository
        self._lock = lock
        self._settings = settings
        self._conversion_scheduler = conversion_scheduler

    async def upload(
        self,
        content: bytes,
        filename: str,
        taken_at: datetime | None = None,
        location: str | None = None,
        tags: list[str] | None = None,
        caption: str = "",
    ) -> Photo:
        """Validate and store a photo binary, append metadata, and enqueue conversion."""
        image_format = validate_upload(content, self._settings.max_upload_bytes)
        photo_id = uuid4()
        r2_key = _build_r2_key(photo_id, taken_at, image_format)
        await self._storage.put_photo(r2_key, content, image_format.content_type)
        photo = Photo(
            id=photo_id,
            r2_key=r2_key,
            filename=filename,
            taken_at=taken_at,
            location=location,
            tags=tags or [],
            caption=caption,
            source_format=image_format,
            processing_status="pending",
        )
        async with self._lock:
            self._album.add(photo)
            try:
                await self._repository.save(self._album)
            except Exception:
                self._album.remove(photo_id)
                try:
                    await self._storage.delete_photo(r2_key)
                except Exception:
                    logger.warning("Failed to delete orphan photo object %s", r2_key)
                raise
        if self._conversion_scheduler is not None:
            self._conversion_scheduler(photo.id)
        return photo

    def get(self, photo_id: UUID) -> Photo | None:
        return self._album.get(photo_id)

    async def delete_photos(self, photo_ids: list[UUID]) -> tuple[list[UUID], list[UUID]]:
        """Delete photos from the index and then remove all their R2 objects."""
        missing: list[UUID] = []
        removed: list[Photo] = []
        async with self._lock:
            for photo_id in dict.fromkeys(photo_ids):
                photo = self._album.get(photo_id)
                if photo is None:
                    missing.append(photo_id)
                    continue
                removed.append(photo)
                self._album.remove(photo_id)
            if removed:
                try:
                    await self._repository.save(self._album)
                except Exception:
                    for photo in removed:
                        self._album.add(photo)
                    raise

        for photo in removed:
            for key in (photo.r2_key, photo.webp_key, photo.jpeg_key):
                if key is None:
                    continue
                try:
                    await self._storage.delete_photo(key)
                except Exception:
                    logger.warning("Failed to delete photo object %s", key)
        return [photo.id for photo in removed], missing

    async def get_content(
        self,
        photo_id: UUID,
        variant: str = "original",
    ) -> tuple[AsyncIterator[bytes], str] | None:
        photo = self._album.get(photo_id)
        if photo is None:
            return None
        key = getattr(photo, _KEY_FIELDS[variant])
        if key is None:
            return None
        return await self._storage.get_photo(key)

    def plan_archive(self, photo_ids: list[UUID], archive_format: str) -> list[ArchiveEntry]:
        """Plan ZIP entries for existing photos and the requested download format."""
        photos = [
            photo
            for photo_id in dict.fromkeys(photo_ids)
            if (photo := self._album.get(photo_id)) is not None
        ]
        if not photos:
            return []
        return plan_archive_entries(photos, archive_format)

    async def stream_archive(self, entries: list[ArchiveEntry]) -> AsyncIterator[bytes]:
        """Stream a ZIP archive for the given planned entries."""
        async for chunk in stream_zip(entries, self._storage):
            yield chunk


def _build_r2_key(photo_id: UUID, taken_at: datetime | None, image_format: ImageFormat) -> str:
    timestamp = taken_at or datetime.now(UTC)
    return f"photos/{timestamp.year:04d}/{timestamp.month:02d}/{photo_id}.{image_format.extension}"
