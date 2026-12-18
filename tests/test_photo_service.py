import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

import pytest

from app.config import Settings
from app.domain.album import Album
from app.domain.image_format import ImageTooLargeError, UnsupportedImageFormatError
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.photo_service import PhotoService
from tests.helpers import FakeR2Client, collect_stream, make_image_bytes, make_settings

_MISSING_ID = UUID("12345678-1234-5678-1234-567812345678")


def _service(
    settings: Settings | None = None,
    scheduler: Callable[[UUID], None] | None = None,
) -> tuple[PhotoService, FakeR2Client]:
    client = FakeR2Client()
    album = Album()
    active_settings = settings or make_settings()
    service = PhotoService(
        album,
        R2PhotoStorage(client),
        R2MetadataRepository(client, "index.json"),
        asyncio.Lock(),
        active_settings,
        scheduler,
    )
    return service, client


def test_upload_persists_binary_and_metadata() -> None:
    service, client = _service()
    image = make_image_bytes()
    photo = asyncio.run(service.upload(image, "IMG.jpg"))
    assert client.objects[photo.r2_key] == (image, "image/jpeg")
    assert service.get(photo.id) == photo
    assert photo.processing_status == "pending"


def test_upload_builds_key_from_taken_at() -> None:
    service, _ = _service()
    photo = asyncio.run(
        service.upload(
            make_image_bytes(),
            "IMG.jpg",
            taken_at=datetime(2024, 8, 15, tzinfo=UTC),
        )
    )
    assert photo.r2_key.startswith("photos/2024/08/")
    assert photo.r2_key.endswith(".jpg")


def test_upload_saves_index() -> None:
    service, client = _service()
    asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    assert "index.json" in client.objects


def test_upload_rejects_unsupported_format() -> None:
    service, client = _service()
    with pytest.raises(UnsupportedImageFormatError):
        asyncio.run(service.upload(b"not an image", "a.jpg"))
    assert client.objects == {}


def test_upload_rejects_oversized_file() -> None:
    service, client = _service(make_settings(max_upload_bytes=10))
    with pytest.raises(ImageTooLargeError):
        asyncio.run(service.upload(make_image_bytes(), "a.jpg"))
    assert client.objects == {}


def test_upload_notifies_conversion_scheduler() -> None:
    scheduled: list[UUID] = []
    service, _ = _service(scheduler=scheduled.append)
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    assert scheduled == [photo.id]


def test_get_missing_returns_none() -> None:
    service, _ = _service()
    assert service.get(_MISSING_ID) is None


def test_get_content_returns_original_binary() -> None:
    service, _ = _service()
    image = make_image_bytes()
    photo = asyncio.run(service.upload(image, "IMG.jpg"))
    result = asyncio.run(service.get_content(photo.id))
    assert result is not None
    stream, content_type = result
    assert content_type == "image/jpeg"
    assert asyncio.run(collect_stream(stream)) == image


def test_get_content_missing_variant_returns_none() -> None:
    service, _ = _service()
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    assert asyncio.run(service.get_content(photo.id, "webp")) is None


def test_get_content_missing_photo_returns_none() -> None:
    service, _ = _service()
    assert asyncio.run(service.get_content(_MISSING_ID)) is None


class _FailingRepository:
    async def load(self) -> Album:
        return Album()

    async def save(self, _album: Album) -> None:
        raise RuntimeError("index write failed")


def test_upload_rolls_back_album_and_deletes_object_when_index_save_fails() -> None:
    client = FakeR2Client()
    album = Album()
    service = PhotoService(
        album,
        R2PhotoStorage(client),
        _FailingRepository(),  # type: ignore[arg-type]
        asyncio.Lock(),
        make_settings(),
    )
    with pytest.raises(RuntimeError, match="index write failed"):
        asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    assert album.all() == []
    assert client.objects == {}
    assert len(client.deleted) == 1


def test_delete_photos_removes_all_variants_and_index() -> None:
    service, client = _service()
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    client.objects[photo.r2_key + ".webp"] = (b"webp", "image/webp")
    photo_with_variants = photo.model_copy(
        update={"webp_key": photo.r2_key + ".webp", "processing_status": "ready"}
    )
    assert service._album is not None  # type: ignore[attr-defined]
    service._album.add(photo_with_variants)  # type: ignore[attr-defined]

    deleted, missing = asyncio.run(service.delete_photos([photo.id]))
    assert deleted == [photo.id]
    assert missing == []
    assert photo.r2_key not in client.objects
    assert photo.r2_key + ".webp" not in client.objects
    assert photo.r2_key + ".webp" in client.deleted
    assert service.get(photo.id) is None
