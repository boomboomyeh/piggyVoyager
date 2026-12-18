import asyncio
from datetime import UTC, datetime
from uuid import UUID

import pytest

from app.domain.album import Album
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.photo_service import PhotoService
from tests.helpers import FakeR2Client, collect_stream

_MISSING_ID = UUID("12345678-1234-5678-1234-567812345678")


def _service() -> tuple[PhotoService, FakeR2Client]:
    client = FakeR2Client()
    album = Album()
    service = PhotoService(
        album,
        R2PhotoStorage(client),
        R2MetadataRepository(client, "index.json"),
        asyncio.Lock(),
    )
    return service, client


def test_upload_persists_binary_and_metadata() -> None:
    service, client = _service()
    photo = asyncio.run(service.upload(b"data", "IMG.jpg", "image/jpeg"))
    assert client.objects[photo.r2_key] == (b"data", "image/jpeg")
    assert service.get(photo.id) == photo


def test_upload_builds_key_from_taken_at() -> None:
    service, _ = _service()
    photo = asyncio.run(
        service.upload(b"data", "IMG.jpg", "image/jpeg", taken_at=datetime(2024, 8, 15, tzinfo=UTC))
    )
    assert photo.r2_key.startswith("photos/2024/08/")
    assert photo.r2_key.endswith(".jpg")


def test_upload_saves_index() -> None:
    service, client = _service()
    asyncio.run(service.upload(b"data", "IMG.jpg", "image/jpeg"))
    assert "index.json" in client.objects


def test_get_missing_returns_none() -> None:
    service, _ = _service()
    assert service.get(_MISSING_ID) is None


def test_get_content_returns_binary() -> None:
    service, _ = _service()
    photo = asyncio.run(service.upload(b"data", "IMG.jpg", "image/jpeg"))
    result = asyncio.run(service.get_content(photo.id))
    assert result is not None
    stream, content_type = result
    assert content_type == "image/jpeg"
    assert asyncio.run(collect_stream(stream)) == b"data"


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
    )
    with pytest.raises(RuntimeError, match="index write failed"):
        asyncio.run(service.upload(b"data", "IMG.jpg", "image/jpeg"))
    assert album.all() == []
    assert client.objects == {}
    assert len(client.deleted) == 1
