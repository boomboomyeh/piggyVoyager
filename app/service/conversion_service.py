import asyncio
import logging
from contextlib import suppress
from pathlib import Path
from uuid import UUID

from app.domain.album import Album
from app.domain.geo import GeoPoint
from app.domain.image_format import ImageFormat, detect_image_format
from app.domain.photo import ProcessingStatus
from app.service.protocols.exif_extractor import ExifExtractorProtocol
from app.service.protocols.geocoder import GeocoderProtocol
from app.service.protocols.image_converter import ImageConverterProtocol
from app.service.protocols.metadata_repository import MetadataRepositoryProtocol
from app.service.protocols.photo_storage import PhotoStorageProtocol

logger = logging.getLogger(__name__)

_MAX_ERROR_LENGTH = 500


class ConversionService:
    """In-process queue and single worker for asynchronous image conversion."""

    def __init__(
        self,
        album: Album,
        storage: PhotoStorageProtocol,
        repository: MetadataRepositoryProtocol,
        lock: asyncio.Lock,
        converter: ImageConverterProtocol,
        exif_extractor: ExifExtractorProtocol,
        geocoder: GeocoderProtocol,
    ) -> None:
        self._album = album
        self._storage = storage
        self._repository = repository
        self._lock = lock
        self._converter = converter
        self._exif_extractor = exif_extractor
        self._geocoder = geocoder
        self._queue: asyncio.Queue[UUID] = asyncio.Queue()
        self._queued: set[UUID] = set()
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        task = self._task
        if task is None:
            return
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        self._task = None

    def enqueue(self, photo_id: UUID) -> None:
        if photo_id in self._queued:
            return
        self._queued.add(photo_id)
        self._queue.put_nowait(photo_id)

    def recover_pending(self) -> None:
        for photo in self._album.all():
            if photo.processing_status in ("pending", "processing"):
                self.enqueue(photo.id)

    async def _run(self) -> None:
        while True:
            photo_id = await self._queue.get()
            try:
                await self._process(photo_id)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Conversion task failed unexpectedly for %s", photo_id)
            finally:
                self._queued.discard(photo_id)
                self._queue.task_done()

    async def _process(self, photo_id: UUID) -> None:
        photo = self._album.get(photo_id)
        if photo is None:
            return
        await self._set_status(photo_id, "processing", None)
        photo = self._album.get(photo_id)
        if photo is None:
            return

        original = await self._storage.read_photo(photo.r2_key)
        if original is None:
            await self._fail(photo_id, "原始文件不存在")
            return
        content, _ = original
        image_format = detect_image_format(content)
        if image_format is None:
            await self._fail(photo_id, "无法识别的图片格式")
            return

        geo = await self._extract_geo(photo_id, content, image_format)
        if geo is not None:
            logger.info("EXIF GPS extracted for %s", photo_id)
        uploaded_keys: list[str] = []
        try:
            result = await asyncio.to_thread(self._converter.convert, content, image_format)
            thumb_key = _variant_key(photo.r2_key, "thumb.webp")
            await self._storage.put_photo(thumb_key, result.thumb, "image/webp")
            uploaded_keys.append(thumb_key)
            webp_key = _variant_key(photo.r2_key, "webp")
            await self._storage.put_photo(webp_key, result.webp, "image/webp")
            uploaded_keys.append(webp_key)
            jpeg_key: str | None = None
            if result.jpeg is not None:
                jpeg_key = _variant_key(photo.r2_key, "jpg")
                await self._storage.put_photo(jpeg_key, result.jpeg, "image/jpeg")
                uploaded_keys.append(jpeg_key)
        except Exception as exc:
            await self._cleanup_keys(uploaded_keys)
            await self._fail(photo_id, str(exc))
            return

        await self._finish(photo_id, thumb_key, webp_key, jpeg_key, geo, uploaded_keys)
        if geo is not None:
            await self._fill_location(photo_id, geo)

    async def _set_status(
        self,
        photo_id: UUID,
        status: ProcessingStatus,
        error: str | None,
    ) -> None:
        async with self._lock:
            photo = self._album.get(photo_id)
            if photo is None:
                return
            updated = photo.model_copy(
                update={"processing_status": status, "processing_error": error}
            )
            self._album.add(updated)
            await self._save_index(photo_id)

    async def _extract_geo(
        self,
        photo_id: UUID,
        content: bytes,
        image_format: ImageFormat,
    ) -> GeoPoint | None:
        try:
            return await asyncio.to_thread(self._exif_extractor.extract, content, image_format)
        except Exception:
            logger.warning("Failed to extract EXIF GPS for %s", photo_id, exc_info=True)
            return None

    async def _finish(
        self,
        photo_id: UUID,
        thumb_key: str,
        webp_key: str,
        jpeg_key: str | None,
        geo: GeoPoint | None,
        uploaded_keys: list[str],
    ) -> None:
        cleanup = False
        async with self._lock:
            current = self._album.get(photo_id)
            if current is None:
                cleanup = True
            else:
                updates: dict[str, object] = {
                    "thumb_key": thumb_key,
                    "webp_key": webp_key,
                    "jpeg_key": jpeg_key,
                    "processing_status": "ready",
                    "processing_error": None,
                }
                if geo is not None and current.geo is None and current.location_source is None:
                    updates["geo"] = geo
                    updates["location_source"] = "exif"
                updated = current.model_copy(update=updates)
                self._album.add(updated)
                try:
                    await self._repository.save(self._album)
                except Exception:
                    logger.exception("Failed to persist converted photo %s", photo_id)
                    self._album.add(current)
                    cleanup = True
        if cleanup:
            await self._cleanup_keys(uploaded_keys)

    async def _fill_location(self, photo_id: UUID, geo: GeoPoint) -> None:
        current = self._album.get(photo_id)
        if current is None or current.location is not None or current.location_source != "exif":
            return
        try:
            location = await self._geocoder.reverse(geo)
        except Exception:
            logger.warning("Reverse geocoding failed for %s", photo_id, exc_info=True)
            return
        if not location:
            return
        async with self._lock:
            current = self._album.get(photo_id)
            if current is None or current.location is not None or current.location_source != "exif":
                return
            updated = current.model_copy(update={"location": location})
            self._album.add(updated)
            await self._save_index(photo_id)
            logger.info("Reverse geocoding filled location for %s", photo_id)

    async def _fail(self, photo_id: UUID, error: str) -> None:
        message = error[:_MAX_ERROR_LENGTH] if error else "图片转换失败"
        logger.warning("Image conversion failed for %s: %s", photo_id, message)
        await self._set_status(photo_id, "failed", message)

    async def _save_index(self, photo_id: UUID) -> None:
        try:
            await self._repository.save(self._album)
        except Exception:
            logger.exception("Failed to persist conversion status for %s", photo_id)

    async def _cleanup_keys(self, keys: list[str]) -> None:
        for key in keys:
            try:
                await self._storage.delete_photo(key)
            except Exception:
                logger.warning("Failed to delete conversion artifact %s", key)


def _variant_key(r2_key: str, suffix: str) -> str:
    return Path(r2_key).with_suffix(f".{suffix}").as_posix()
