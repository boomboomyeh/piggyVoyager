import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from app.config import Settings
from app.domain.album import Album
from app.domain.image_format import (
    ImageFormat,
    ImageTooLargeError,
    UnsupportedImageFormatError,
)
from app.domain.photo import Photo
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.photo_service import (
    InvalidLocationUpdateError,
    PhotoService,
    PhotoUpdate,
    UploadConfirmationError,
)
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


def test_upload_builds_key_from_created_at() -> None:
    service, _ = _service()
    now = datetime.now(UTC)
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    assert photo.r2_key.startswith(f"photos/{now.year:04d}/{now.month:02d}/")
    assert photo.r2_key.endswith(".jpg")
    assert photo.created_at.tzinfo is not None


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


def test_update_locations_dedupes_ids_and_reports_missing() -> None:
    service, _ = _service()
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))

    updated, missing = asyncio.run(
        service.update_locations(
            [photo.id, photo.id, _MISSING_ID],
            location="Tokyo",
            geo=None,
            source="map",
        )
    )

    assert [item.id for item in updated] == [photo.id]
    assert missing == [_MISSING_ID]
    assert service.get(photo.id).location == "Tokyo"
    assert service.get(photo.id).location_source == "map"


def test_update_photo_updates_metadata_and_favorite() -> None:
    service, _ = _service()
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    updated = asyncio.run(
        service.update_photo(
            photo.id,
            PhotoUpdate(
                caption="  new caption  ",
                tags=[" Tokyo ", "trip", "trip", ""],
                favorite=True,
            ),
        )
    )
    assert updated is not None
    assert updated.caption == "new caption"
    assert updated.tags == ["Tokyo", "trip"]
    assert updated.favorite is True
    assert updated.location == photo.location
    assert service.get(photo.id) == updated


def test_update_photo_rejects_location_without_source() -> None:
    service, _ = _service()
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    with pytest.raises(InvalidLocationUpdateError, match="请指定位置来源"):
        asyncio.run(
            service.update_photo(
                photo.id,
                PhotoUpdate(location_set=True, location="Tokyo", geo=None, source=None),
            )
        )


def test_update_photos_updates_batch_atomically_once() -> None:
    service, client = _service()
    first = asyncio.run(
        service.upload(
            make_image_bytes(),
            "a.jpg",
            location="Tokyo",
            tags=["old"],
            caption="old",
        )
    )
    second = asyncio.run(
        service.upload(
            make_image_bytes(),
            "b.jpg",
            location="Tokyo",
            tags=["old"],
            caption="old",
        )
    )
    client.puts.clear()
    updated, missing = asyncio.run(
        service.update_photos(
            [first.id, second.id, first.id, _MISSING_ID],
            PhotoUpdate(caption="  new  ", tags=[" happy ", "happy", ""], favorite=True),
        )
    )
    assert [photo.id for photo in updated] == [first.id, second.id]
    assert missing == [_MISSING_ID]
    for photo in (service.get(first.id), service.get(second.id)):
        assert photo is not None
        assert photo.caption == "new"
        assert photo.tags == ["happy"]
        assert photo.favorite is True
        assert photo.location == "Tokyo"
    assert len(client.puts) == 1


def test_update_photos_toggles_hidden_atomically() -> None:
    service, _ = _service()
    first = asyncio.run(service.upload(make_image_bytes(), "a.jpg"))
    second = asyncio.run(service.upload(make_image_bytes(), "b.jpg"))
    updated, missing = asyncio.run(
        service.update_photos([first.id, second.id], PhotoUpdate(hidden=True))
    )
    assert [photo.id for photo in updated] == [first.id, second.id]
    assert missing == []
    assert service.get(first.id).hidden is True
    assert service.get(second.id).hidden is True
    updated, _ = asyncio.run(service.update_photos([first.id], PhotoUpdate(hidden=False)))
    assert updated[0].hidden is False
    assert service.get(second.id).hidden is True


def test_update_favorites_updates_multiple_photos() -> None:
    service, _ = _service()
    first = asyncio.run(service.upload(make_image_bytes(), "a.jpg"))
    second = asyncio.run(service.upload(make_image_bytes(), "b.jpg"))
    updated, missing = asyncio.run(
        service.update_favorites([first.id, second.id, _MISSING_ID], favorite=True)
    )
    assert [photo.id for photo in updated] == [first.id, second.id]
    assert missing == [_MISSING_ID]
    assert service.get(first.id).favorite is True
    assert service.get(second.id).favorite is True


def test_update_locations_rolls_back_when_index_save_fails() -> None:
    client = FakeR2Client()
    photo = Photo(id=uuid4(), r2_key="photos/2024/08/a.jpg", filename="a.jpg")
    album = Album([photo])
    service = PhotoService(
        album,
        R2PhotoStorage(client),
        _FailingRepository(),  # type: ignore[arg-type]
        asyncio.Lock(),
        make_settings(),
    )

    with pytest.raises(RuntimeError, match="index write failed"):
        asyncio.run(
            service.update_locations(
                [photo.id],
                location="Tokyo",
                geo=None,
                source="manual",
            )
        )
    assert album.get(photo.id) == photo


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


def test_presign_uploads_returns_urls_and_errors() -> None:
    service, _ = _service()
    max_bytes = 50 * 1024 * 1024
    uploads, errors = asyncio.run(
        service.presign_uploads(
            [
                (0, "IMG_001.CR2", 1024),
                (1, "bad.gif", 10),
                (2, "big.jpg", max_bytes + 1),
            ]
        )
    )
    assert len(uploads) == 1
    upload = uploads[0]
    assert upload.index == 0
    assert upload.key.startswith("photos/")
    assert upload.key.endswith(f"{upload.photo_id}.cr2")
    assert upload.headers == {"Content-Type": "image/x-canon-cr2"}
    assert "X-Amz-Expires=3600" in upload.upload_url
    assert [(error.index, error.code) for error in errors] == [
        (1, "validation_error"),
        (2, "payload_too_large"),
    ]


def test_confirm_upload_registers_valid_object() -> None:
    scheduled: list[UUID] = []
    service, client = _service(scheduler=scheduled.append)
    image = make_image_bytes()
    uploads, _ = asyncio.run(service.presign_uploads([(0, "IMG.jpg", len(image))]))
    upload = uploads[0]
    client.objects[upload.key] = (image, "image/jpeg")

    photo = asyncio.run(service.confirm_upload(upload.photo_id, upload.key, "IMG.jpg"))

    assert photo.id == upload.photo_id
    assert photo.source_format is ImageFormat.JPEG
    assert photo.processing_status == "pending"
    assert service.get(photo.id) == photo
    assert scheduled == [photo.id]


def test_confirm_upload_rejects_mismatched_magic_and_deletes_object() -> None:
    service, client = _service()
    uploads, _ = asyncio.run(service.presign_uploads([(0, "IMG.jpg", 4)]))
    upload = uploads[0]
    client.objects[upload.key] = (b"nope", "image/jpeg")

    with pytest.raises(UploadConfirmationError):
        asyncio.run(service.confirm_upload(upload.photo_id, upload.key, "IMG.jpg"))
    assert upload.key in client.deleted
    assert service.get(upload.photo_id) is None


def test_confirm_upload_rejects_oversized_actual_object() -> None:
    service, client = _service(make_settings(max_upload_bytes=4))
    uploads, _ = asyncio.run(service.presign_uploads([(0, "IMG.jpg", 4)]))
    upload = uploads[0]
    image = make_image_bytes()
    client.objects[upload.key] = (image, "image/jpeg")

    with pytest.raises(ImageTooLargeError):
        asyncio.run(service.confirm_upload(upload.photo_id, upload.key, "IMG.jpg"))
    assert upload.key in client.deleted


def test_confirm_upload_rejects_bad_key_and_missing_object() -> None:
    service, _ = _service()
    uploads, _ = asyncio.run(service.presign_uploads([(0, "IMG.jpg", 4)]))
    upload = uploads[0]

    with pytest.raises(UploadConfirmationError):
        asyncio.run(service.confirm_upload(uuid4(), upload.key, "IMG.jpg"))
    with pytest.raises(UploadConfirmationError):
        asyncio.run(service.confirm_upload(upload.photo_id, upload.key, "IMG.jpg"))


def test_present_photo_attaches_presigned_variant_urls() -> None:
    service, _ = _service()
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    pending_data = asyncio.run(service.present_photo(photo))
    assert pending_data["thumb_url"] is None
    assert pending_data["display_url"] is None

    ready = photo.model_copy(
        update={
            "thumb_key": "photos/2024/08/a.thumb.webp",
            "webp_key": "photos/2024/08/a.webp",
            "processing_status": "ready",
        }
    )
    service._album.add(ready)  # type: ignore[attr-defined]
    data = asyncio.run(service.present_photo(ready))
    assert "photos/2024/08/a.thumb.webp" in data["thumb_url"]
    assert "photos/2024/08/a.webp" in data["display_url"]


def test_create_download_links_resolves_formats() -> None:
    service, _ = _service()
    photo = asyncio.run(service.upload(make_image_bytes(), "IMG.jpg"))
    ready = photo.model_copy(
        update={
            "webp_key": "photos/2024/08/a.webp",
            "processing_status": "ready",
        }
    )
    service._album.add(ready)  # type: ignore[attr-defined]

    links = asyncio.run(service.create_download_links([ready.id], ["original", "webp"]))
    assert len(links) == 2
    assert links[0].url.startswith("https://fake-r2.example/")
    assert any(link.url.endswith("?X-Amz-Expires=3600") for link in links)
