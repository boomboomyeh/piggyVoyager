import asyncio
from uuid import uuid4

from app.domain.album import Album
from app.domain.photo import Photo
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.conversion_service import ConversionService
from app.service.protocols.image_converter import ConversionResult
from tests.helpers import FakeR2Client, make_image_bytes


class _FakeConverter:
    def __init__(self, *, fail: bool = False) -> None:
        self._fail = fail

    def convert(self, _content: bytes, _image_format: object) -> ConversionResult:
        if self._fail:
            raise RuntimeError("decode failed")
        return ConversionResult(thumb=b"thumb-bytes", webp=b"webp-bytes", jpeg=b"jpeg-bytes")


def _pending_photo(r2_key: str = "photos/2024/08/abc.jpg") -> Photo:
    return Photo(
        id=uuid4(),
        r2_key=r2_key,
        filename="IMG.jpg",
        processing_status="pending",
    )


async def _wait_for_status(album: Album, photo_id: object, status: str) -> Photo:
    for _ in range(200):
        photo = album.get(photo_id)  # type: ignore[arg-type]
        if photo is not None and photo.processing_status == status:
            return photo
        await asyncio.sleep(0.01)
    raise AssertionError(f"photo status did not become {status}")


def test_conversion_worker_produces_variants_and_saves_index() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        image = make_image_bytes()
        photo = _pending_photo()
        client.objects[photo.r2_key] = (image, "image/jpeg")
        album = Album([photo])
        repo = R2MetadataRepository(client, "index.json")
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            repo,
            asyncio.Lock(),
            _FakeConverter(),
        )
        service.start()
        service.enqueue(photo.id)
        ready = await _wait_for_status(album, photo.id, "ready")
        await service.stop()

        assert ready.thumb_key == "photos/2024/08/abc.thumb.webp"
        assert ready.webp_key == "photos/2024/08/abc.webp"
        assert ready.jpeg_key == "photos/2024/08/abc.jpg"
        assert client.objects["photos/2024/08/abc.thumb.webp"] == (b"thumb-bytes", "image/webp")
        assert client.objects["photos/2024/08/abc.webp"] == (b"webp-bytes", "image/webp")
        assert "index.json" in client.objects

    asyncio.run(_run())


def test_conversion_worker_marks_failed_on_error() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        photo = _pending_photo()
        client.objects[photo.r2_key] = (make_image_bytes(), "image/jpeg")
        album = Album([photo])
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            R2MetadataRepository(client, "index.json"),
            asyncio.Lock(),
            _FakeConverter(fail=True),
        )
        service.start()
        service.enqueue(photo.id)
        failed = await _wait_for_status(album, photo.id, "failed")
        await service.stop()

        assert failed.processing_error == "decode failed"
        assert failed.webp_key is None

    asyncio.run(_run())


def test_recover_pending_enqueues_unfinished_photos() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        pending = _pending_photo()
        client.objects[pending.r2_key] = (make_image_bytes(), "image/jpeg")
        processing = _pending_photo("photos/2024/08/def.jpg").model_copy(
            update={"processing_status": "processing"}
        )
        ready = Photo(id=uuid4(), r2_key="photos/2024/08/ghi.jpg", filename="g.jpg")
        album = Album([pending, processing, ready])
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            R2MetadataRepository(client, "index.json"),
            asyncio.Lock(),
            _FakeConverter(),
        )
        service.recover_pending()
        assert service._queued == {pending.id, processing.id}  # type: ignore[attr-defined]

    asyncio.run(_run())
