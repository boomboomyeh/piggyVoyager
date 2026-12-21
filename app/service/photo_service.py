import asyncio
import logging
from collections.abc import AsyncIterator, Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.config import Settings
from app.domain.album import Album
from app.domain.geo import EditableLocationSource, GeoPoint
from app.domain.image_format import (
    ImageFormat,
    ImageTooLargeError,
    detect_image_format,
    format_from_filename,
    validate_upload,
)
from app.domain.photo import Photo
from app.domain.place import PlaceSummary
from app.service.photo_archive import (
    ArchiveEntry,
    plan_archive_entries,
    plan_download_entries,
    stream_zip,
)
from app.service.protocols.metadata_repository import MetadataRepositoryProtocol
from app.service.protocols.photo_storage import PhotoStorageProtocol

logger = logging.getLogger(__name__)

_KEY_FIELDS = {
    "original": "r2_key",
    "thumb": "thumb_key",
    "webp": "webp_key",
    "jpeg": "jpeg_key",
}

_HEADER_PREFIX_BYTES = 32


class UploadConfirmationError(ValueError):
    """Raised when a directly uploaded object fails registration checks."""


class InvalidLocationUpdateError(ValueError):
    """Raised when a location edit is missing its source."""


@dataclass(frozen=True)
class PresignedUpload:
    """Presigned PUT information returned for one direct upload file."""

    index: int
    filename: str
    photo_id: UUID
    key: str
    upload_url: str
    headers: dict[str, str]
    expires_in: int


@dataclass(frozen=True)
class UploadError:
    """Per-file validation error for presign / confirm operations."""

    index: int
    filename: str
    code: str
    message: str


@dataclass(frozen=True)
class DownloadLink:
    """Presigned GET link for one downloadable file."""

    filename: str
    url: str


@dataclass(frozen=True)
class PhotoUpdate:
    """Partial metadata update for a single photo."""

    caption: str | None = None
    tags: list[str] | None = None
    favorite: bool | None = None
    hidden: bool | None = None
    location_set: bool = False
    location: str | None = None
    geo: GeoPoint | None = None
    source: EditableLocationSource | None = None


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
        location: str | None = None,
        tags: list[str] | None = None,
        caption: str = "",
    ) -> Photo:
        """Validate and store a photo binary, append metadata, and enqueue conversion."""
        image_format = validate_upload(content, self._settings.max_upload_bytes)
        photo_id = uuid4()
        now = datetime.now(UTC)
        r2_key = _build_r2_key(photo_id, now, image_format)
        await self._storage.put_photo(r2_key, content, image_format.content_type)
        photo = Photo(
            id=photo_id,
            r2_key=r2_key,
            filename=filename,
            location=location,
            tags=tags or [],
            caption=caption,
            created_at=now,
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

    async def update_photos(
        self,
        photo_ids: list[UUID],
        update: PhotoUpdate,
    ) -> tuple[list[Photo], list[UUID]]:
        """Apply a partial metadata update to one or more photos atomically."""
        changes = _build_photo_changes(update)
        if not changes:
            missing = [
                photo_id
                for photo_id in dict.fromkeys(photo_ids)
                if self._album.get(photo_id) is None
            ]
            return [], missing
        return await self._update_photos(
            photo_ids,
            lambda now: {**changes, "updated_at": now},
        )

    async def update_locations(
        self,
        photo_ids: list[UUID],
        *,
        location: str | None,
        geo: GeoPoint | None,
        source: EditableLocationSource | None,
    ) -> tuple[list[Photo], list[UUID]]:
        """Update location fields for one or more photos atomically."""
        return await self.update_photos(
            photo_ids,
            PhotoUpdate(
                location_set=True,
                location=location,
                geo=geo,
                source=source,
            ),
        )

    async def update_photo(self, photo_id: UUID, update: PhotoUpdate) -> Photo | None:
        """Apply a partial metadata update to one photo atomically."""
        changes = _build_photo_changes(update)
        if not changes:
            return self._album.get(photo_id)
        updated, _ = await self._update_photos(
            [photo_id],
            lambda now: {**changes, "updated_at": now},
        )
        return updated[0] if updated else None

    async def update_favorites(
        self,
        photo_ids: list[UUID],
        *,
        favorite: bool,
    ) -> tuple[list[Photo], list[UUID]]:
        """Set or clear favorite status for one or more photos atomically."""
        return await self.update_photos(photo_ids, PhotoUpdate(favorite=favorite))

    async def _update_photos(
        self,
        photo_ids: list[UUID],
        build_changes: Callable[[datetime], dict[str, object]],
    ) -> tuple[list[Photo], list[UUID]]:
        now = datetime.now(UTC)
        updated_photos: list[Photo] = []
        original_photos: list[Photo] = []
        missing: list[UUID] = []
        async with self._lock:
            for photo_id in dict.fromkeys(photo_ids):
                photo = self._album.get(photo_id)
                if photo is None:
                    missing.append(photo_id)
                    continue
                updated = photo.model_copy(update=build_changes(now))
                original_photos.append(photo)
                updated_photos.append(updated)
                self._album.add(updated)
            if updated_photos:
                try:
                    await self._repository.save(self._album)
                except Exception:
                    for photo in original_photos:
                        self._album.add(photo)
                    raise
        return updated_photos, missing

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
            for key in (photo.r2_key, photo.thumb_key, photo.webp_key, photo.jpeg_key):
                if key is None:
                    continue
                try:
                    await self._storage.delete_photo(key)
                except Exception:
                    logger.warning("Failed to delete photo object %s", key)
        return [photo.id for photo in removed], missing

    async def presign_uploads(
        self,
        files: list[tuple[int, str, int]],
    ) -> tuple[list[PresignedUpload], list[UploadError]]:
        """Validate upload metadata and create presigned PUT URLs for direct R2 upload."""
        expired = self._settings.presigned_url_expires_seconds
        now = datetime.now(UTC)
        uploads: list[PresignedUpload] = []
        errors: list[UploadError] = []
        for index, filename, size in files:
            image_format = format_from_filename(filename)
            if image_format is None:
                errors.append(
                    UploadError(
                        index=index,
                        filename=filename,
                        code="validation_error",
                        message="不支持的图片格式，仅支持 jpg/jpeg/png/webp/cr2/heif",
                    )
                )
                continue
            if size <= 0:
                errors.append(
                    UploadError(
                        index=index,
                        filename=filename,
                        code="validation_error",
                        message="文件不能为空",
                    )
                )
                continue
            if size > self._settings.max_upload_bytes:
                limit_mb = self._settings.max_upload_bytes // (1024 * 1024)
                errors.append(
                    UploadError(
                        index=index,
                        filename=filename,
                        code="payload_too_large",
                        message=f"文件大小超过限制（最大 {limit_mb}MB）",
                    )
                )
                continue
            photo_id = uuid4()
            key = f"photos/{now.year:04d}/{now.month:02d}/{photo_id}.{image_format.extension}"
            upload_url = await self._storage.presign_put(key, image_format.content_type, expired)
            uploads.append(
                PresignedUpload(
                    index=index,
                    filename=filename,
                    photo_id=photo_id,
                    key=key,
                    upload_url=upload_url,
                    headers={"Content-Type": image_format.content_type},
                    expires_in=expired,
                )
            )
        return uploads, errors

    async def confirm_upload(
        self,
        photo_id: UUID,
        key: str,
        filename: str,
        *,
        location: str | None = None,
        tags: list[str] | None = None,
        caption: str = "",
    ) -> Photo:
        """Validate an object uploaded directly to R2 and register its metadata."""
        image_format = format_from_filename(filename)
        if image_format is None:
            raise UploadConfirmationError("不支持的图片格式，仅支持 jpg/jpeg/png/webp/cr2/heif")
        if not _is_expected_key(key, photo_id, image_format):
            raise UploadConfirmationError("上传对象与照片信息不匹配")
        if self._album.get(photo_id) is not None:
            raise UploadConfirmationError("照片已存在")

        head = await self._storage.head_photo(key)
        if head is None:
            raise UploadConfirmationError("上传文件不存在")
        size, _content_type = head
        if size <= 0:
            await self._delete_quietly(key)
            raise UploadConfirmationError("上传文件为空")
        if size > self._settings.max_upload_bytes:
            await self._delete_quietly(key)
            limit_mb = self._settings.max_upload_bytes // (1024 * 1024)
            raise ImageTooLargeError(f"文件大小超过限制（最大 {limit_mb}MB）")

        prefix = await self._storage.read_photo_prefix(key, _HEADER_PREFIX_BYTES)
        if prefix is None:
            raise UploadConfirmationError("上传文件不存在")
        if detect_image_format(prefix) is not image_format:
            await self._delete_quietly(key)
            raise UploadConfirmationError("文件内容与扩展名不匹配")

        photo = Photo(
            id=photo_id,
            r2_key=key,
            filename=filename,
            location=location,
            tags=tags or [],
            caption=caption,
            source_format=image_format,
            processing_status="pending",
        )
        async with self._lock:
            if self._album.get(photo_id) is not None:
                raise UploadConfirmationError("照片已存在")
            self._album.add(photo)
            try:
                await self._repository.save(self._album)
            except Exception:
                self._album.remove(photo_id)
                await self._delete_quietly(key)
                raise
        if self._conversion_scheduler is not None:
            self._conversion_scheduler(photo.id)
        return photo

    async def _delete_quietly(self, key: str) -> None:
        try:
            await self._storage.delete_photo(key)
        except Exception:
            logger.warning("Failed to delete invalid upload object %s", key)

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
        photos = self._existing_photos(photo_ids)
        if not photos:
            return []
        return plan_archive_entries(photos, archive_format)

    async def stream_archive(self, entries: list[ArchiveEntry]) -> AsyncIterator[bytes]:
        """Stream a ZIP archive for the given planned entries."""
        async for chunk in stream_zip(entries, self._storage):
            yield chunk

    def plan_download_links(
        self,
        photo_ids: list[UUID],
        formats: Sequence[str],
    ) -> list[ArchiveEntry]:
        """Plan download entries for one or more selected formats."""
        photos = self._existing_photos(photo_ids)
        if not photos:
            return []
        return plan_download_entries(photos, formats)

    async def create_download_links(
        self,
        photo_ids: list[UUID],
        formats: Sequence[str],
    ) -> list[DownloadLink]:
        """Build presigned GET links for the requested photos and formats."""
        entries = self.plan_download_links(photo_ids, formats)
        expired = self._settings.presigned_url_expires_seconds
        links: list[DownloadLink] = []
        for entry in entries:
            url = await self._storage.presign_get(entry.r2_key, expired)
            links.append(DownloadLink(filename=entry.filename, url=url))
        return links

    async def present_photo(self, photo: Photo) -> dict:
        """Serialize a photo and attach presigned URLs for its WebP variants."""
        data = photo.model_dump(mode="json")
        expired = self._settings.presigned_url_expires_seconds
        if photo.thumb_key is not None:
            data["thumb_url"] = await self._storage.presign_get(photo.thumb_key, expired)
        else:
            data["thumb_url"] = None
        if photo.webp_key is not None:
            data["display_url"] = await self._storage.presign_get(photo.webp_key, expired)
        else:
            data["display_url"] = None
        return data

    async def present_photos(self, photos: list[Photo]) -> list[dict]:
        """Serialize multiple photos with presigned preview URLs."""
        return [await self.present_photo(photo) for photo in photos]

    async def present_place_summaries(self, places: Sequence[PlaceSummary]) -> list[dict]:
        """Serialize place summaries with a presigned cover thumbnail URL."""
        expired = self._settings.presigned_url_expires_seconds
        result: list[dict] = []
        for place in places:
            data = place.model_dump(mode="json", exclude={"cover"})
            cover = place.cover
            data["cover_photo_id"] = str(cover.id) if cover is not None else None
            data["cover_thumb_url"] = None
            if cover is not None and cover.thumb_key is not None:
                data["cover_thumb_url"] = await self._storage.presign_get(
                    cover.thumb_key,
                    expired,
                )
            result.append(data)
        return result

    def _existing_photos(self, photo_ids: list[UUID]) -> list[Photo]:
        return [
            photo
            for photo_id in dict.fromkeys(photo_ids)
            if (photo := self._album.get(photo_id)) is not None
        ]


def _build_photo_changes(update: PhotoUpdate) -> dict[str, object]:
    changes: dict[str, object] = {}
    if update.location_set:
        normalized_location, normalized_source = _normalize_location_update(
            update.location,
            update.geo,
            update.source,
        )
        changes.update(
            {
                "location": normalized_location,
                "geo": update.geo,
                "location_source": normalized_source,
            }
        )
    if update.caption is not None:
        changes["caption"] = update.caption.strip()
    if update.tags is not None:
        changes["tags"] = _normalize_tags(update.tags)
    if update.favorite is not None:
        changes["favorite"] = update.favorite
    if update.hidden is not None:
        changes["hidden"] = update.hidden
    return changes


def _normalize_location(location: str | None) -> str | None:
    if location is None:
        return None
    stripped = location.strip()
    return stripped or None


def _normalize_location_update(
    location: str | None,
    geo: GeoPoint | None,
    source: EditableLocationSource | None,
) -> tuple[str | None, EditableLocationSource | None]:
    normalized_location = _normalize_location(location)
    if normalized_location is None and geo is None:
        return None, None
    if source is None:
        raise InvalidLocationUpdateError("请指定位置来源")
    return normalized_location, source


def _normalize_tags(tags: list[str]) -> list[str]:
    return list(dict.fromkeys(tag.strip() for tag in tags if tag.strip()))


def _build_r2_key(photo_id: UUID, created_at: datetime, image_format: ImageFormat) -> str:
    return (
        f"photos/{created_at.year:04d}/{created_at.month:02d}/{photo_id}.{image_format.extension}"
    )


def _is_expected_key(key: str, photo_id: UUID, image_format: ImageFormat) -> bool:
    parts = key.split("/")
    if len(parts) != 4 or parts[0] != "photos":
        return False
    year, month, object_name = parts[1], parts[2], parts[3]
    if len(year) != 4 or not year.isdigit() or len(month) != 2 or not month.isdigit():
        return False
    return object_name == f"{photo_id}.{image_format.extension}"
