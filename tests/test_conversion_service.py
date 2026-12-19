import asyncio
from uuid import uuid4

from app.domain.album import Album
from app.domain.geo import GeoPoint
from app.domain.photo import Photo
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.conversion_service import ConversionService
from app.service.protocols.image_converter import ConversionResult
from tests.helpers import FakeGeocoder, FakeR2Client, make_image_bytes


class _FakeConverter:
    def __init__(self, *, fail: bool = False) -> None:
        self._fail = fail

    def convert(self, _content: bytes, _image_format: object) -> ConversionResult:
        if self._fail:
            raise RuntimeError("decode failed")
        return ConversionResult(thumb=b"thumb-bytes", webp=b"webp-bytes", jpeg=b"jpeg-bytes")


class _FakeExifExtractor:
    def __init__(
        self,
        result: GeoPoint | None = None,
        *,
        fail: bool = False,
    ) -> None:
        self._result = result
        self._fail = fail

    def extract(self, _content: bytes, _image_format: object) -> GeoPoint | None:
        if self._fail:
            raise RuntimeError("exif failed")
        return self._result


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


async def _wait_for_location(album: Album, photo_id: object, location: str) -> Photo:
    for _ in range(200):
        photo = album.get(photo_id)  # type: ignore[arg-type]
        if photo is not None and photo.location == location:
            return photo
        await asyncio.sleep(0.01)
    raise AssertionError(f"photo location did not become {location}")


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
            _FakeExifExtractor(),
            FakeGeocoder(),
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
            _FakeExifExtractor(),
            FakeGeocoder(),
        )
        service.start()
        service.enqueue(photo.id)
        failed = await _wait_for_status(album, photo.id, "failed")
        await service.stop()

        assert failed.processing_error == "decode failed"
        assert failed.webp_key is None

    asyncio.run(_run())


def test_conversion_worker_fills_exif_geo() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        photo = _pending_photo()
        client.objects[photo.r2_key] = (make_image_bytes(), "image/jpeg")
        album = Album([photo])
        point = GeoPoint(latitude=35.6762, longitude=139.6503)
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            R2MetadataRepository(client, "index.json"),
            asyncio.Lock(),
            _FakeConverter(),
            _FakeExifExtractor(point),
            FakeGeocoder(reverse_result=None),
        )
        service.start()
        service.enqueue(photo.id)
        ready = await _wait_for_status(album, photo.id, "ready")
        await service.stop()

        assert ready.geo == point
        assert ready.location_source == "exif"

    asyncio.run(_run())


def test_conversion_worker_keeps_existing_geo() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        existing = GeoPoint(latitude=10.0, longitude=20.0)
        photo = _pending_photo().model_copy(update={"geo": existing, "location_source": "manual"})
        client.objects[photo.r2_key] = (make_image_bytes(), "image/jpeg")
        album = Album([photo])
        extracted = GeoPoint(latitude=35.6762, longitude=139.6503)
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            R2MetadataRepository(client, "index.json"),
            asyncio.Lock(),
            _FakeConverter(),
            _FakeExifExtractor(extracted),
            FakeGeocoder(),
        )
        service.start()
        service.enqueue(photo.id)
        ready = await _wait_for_status(album, photo.id, "ready")
        await service.stop()

        assert ready.geo == existing
        assert ready.location_source == "manual"

    asyncio.run(_run())


def test_conversion_worker_ignores_exif_failure() -> None:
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
            _FakeConverter(),
            _FakeExifExtractor(fail=True),
            FakeGeocoder(),
        )
        service.start()
        service.enqueue(photo.id)
        ready = await _wait_for_status(album, photo.id, "ready")
        await service.stop()

        assert ready.geo is None
        assert ready.processing_status == "ready"

    asyncio.run(_run())


def test_conversion_worker_fills_location_from_exif_geo() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        photo = _pending_photo()
        client.objects[photo.r2_key] = (make_image_bytes(), "image/jpeg")
        album = Album([photo])
        point = GeoPoint(latitude=35.6762, longitude=139.6503)
        geocoder = FakeGeocoder(reverse_result="东京都")
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            R2MetadataRepository(client, "index.json"),
            asyncio.Lock(),
            _FakeConverter(),
            _FakeExifExtractor(point),
            geocoder,
        )
        service.start()
        service.enqueue(photo.id)
        updated = await _wait_for_location(album, photo.id, "东京都")
        await service.stop()

        assert updated.geo == point
        assert updated.location_source == "exif"
        assert geocoder.reverse_points == [point]

    asyncio.run(_run())


def test_conversion_worker_keeps_existing_location() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        photo = _pending_photo().model_copy(update={"location": "Existing"})
        client.objects[photo.r2_key] = (make_image_bytes(), "image/jpeg")
        album = Album([photo])
        point = GeoPoint(latitude=35.6762, longitude=139.6503)
        geocoder = FakeGeocoder(reverse_result="东京都")
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            R2MetadataRepository(client, "index.json"),
            asyncio.Lock(),
            _FakeConverter(),
            _FakeExifExtractor(point),
            geocoder,
        )
        service.start()
        service.enqueue(photo.id)
        ready = await _wait_for_status(album, photo.id, "ready")
        await service.stop()

        assert ready.location == "Existing"
        assert geocoder.reverse_points == []

    asyncio.run(_run())


def test_conversion_worker_ignores_reverse_geocoding_failure() -> None:
    async def _run() -> None:
        client = FakeR2Client()
        photo = _pending_photo()
        client.objects[photo.r2_key] = (make_image_bytes(), "image/jpeg")
        album = Album([photo])
        point = GeoPoint(latitude=35.6762, longitude=139.6503)
        service = ConversionService(
            album,
            R2PhotoStorage(client),
            R2MetadataRepository(client, "index.json"),
            asyncio.Lock(),
            _FakeConverter(),
            _FakeExifExtractor(point),
            FakeGeocoder(fail=True),
        )
        service.start()
        service.enqueue(photo.id)
        ready = await _wait_for_status(album, photo.id, "ready")
        await asyncio.sleep(0.02)
        await service.stop()

        assert ready.processing_status == "ready"
        assert ready.geo == point
        assert ready.location is None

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
            _FakeExifExtractor(),
            FakeGeocoder(),
        )
        service.recover_pending()
        assert service._queued == {pending.id, processing.id}  # type: ignore[attr-defined]

    asyncio.run(_run())
