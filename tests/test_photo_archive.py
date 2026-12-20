import asyncio
import io
import zipfile
from uuid import UUID

from app.domain.photo import Photo
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.photo_archive import (
    plan_archive_entries,
    plan_download_entries,
    stream_zip,
)
from tests.helpers import FakeR2Client

_CR2_ID = UUID("11111111-1234-5678-1234-567812345678")
_JPG_ID = UUID("22222222-1234-5678-1234-567812345678")


def _cr2_photo() -> Photo:
    return Photo(
        id=_CR2_ID,
        r2_key=f"photos/2024/08/{_CR2_ID}.cr2",
        filename="IMG_001.CR2",
        webp_key=f"photos/2024/08/{_CR2_ID}.webp",
        jpeg_key=f"photos/2024/08/{_CR2_ID}.jpg",
        processing_status="ready",
    )


def _jpg_photo() -> Photo:
    return Photo(
        id=_JPG_ID,
        r2_key=f"photos/2024/08/{_JPG_ID}.jpg",
        filename="IMG_001.CR2",
        webp_key=f"photos/2024/08/{_JPG_ID}.webp",
        processing_status="ready",
    )


def test_plan_archive_applies_format_and_fallback() -> None:
    photos = [_cr2_photo(), _jpg_photo()]

    jpeg_entries = plan_archive_entries(photos, "jpeg")
    assert jpeg_entries[0].r2_key.endswith(".jpg")
    assert jpeg_entries[0].filename.endswith(".jpg")
    assert jpeg_entries[1].r2_key == photos[1].r2_key
    assert jpeg_entries[1].filename == "IMG_001.CR2"
    assert len({entry.filename for entry in jpeg_entries}) == 2

    webp_entries = plan_archive_entries(photos, "webp")
    assert all(entry.filename.endswith(".webp") for entry in webp_entries)
    assert webp_entries[0].filename != webp_entries[1].filename
    assert all(entry.r2_key.endswith(".webp") for entry in webp_entries)


def test_plan_download_entries_supports_multiple_formats_and_dedupes_fallback() -> None:
    cr2_entries = plan_download_entries([_cr2_photo()], ["original", "webp", "jpeg"])
    assert sorted(entry.filename for entry in cr2_entries) == sorted(
        ["IMG_001.CR2", "IMG_001.webp", "IMG_001.jpg"]
    )
    assert len({entry.r2_key for entry in cr2_entries}) == 3
    assert {entry.r2_key for entry in cr2_entries} == {
        f"photos/2024/08/{_CR2_ID}.cr2",
        f"photos/2024/08/{_CR2_ID}.webp",
        f"photos/2024/08/{_CR2_ID}.jpg",
    }

    jpg_entries = plan_download_entries([_jpg_photo()], ["original", "webp", "jpeg"])
    assert len(jpg_entries) == 2
    assert sorted(entry.r2_key for entry in jpg_entries) == sorted(
        [f"photos/2024/08/{_JPG_ID}.jpg", f"photos/2024/08/{_JPG_ID}.webp"]
    )
    assert all(not entry.filename.endswith(".jpg.jpg") for entry in jpg_entries)

    legacy = Photo(id=_JPG_ID, r2_key="photos/2024/08/legacy.jpg", filename="legacy.jpg")
    legacy_entries = plan_download_entries([legacy], ["original", "webp", "jpeg"])
    assert [(entry.filename, entry.r2_key) for entry in legacy_entries] == [
        ("legacy.jpg", "photos/2024/08/legacy.jpg")
    ]


def test_stream_zip_skips_missing_objects() -> None:
    client = FakeR2Client()
    entries = plan_archive_entries([_cr2_photo(), _jpg_photo()], "original")
    client.objects[entries[1].r2_key] = (b"jpeg-bytes", "image/jpeg")

    async def _run() -> bytes:
        return b"".join([chunk async for chunk in stream_zip(entries, R2PhotoStorage(client))])

    data = asyncio.run(_run())
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.namelist() == [entries[1].filename]
        assert archive.read(entries[1].filename) == b"jpeg-bytes"
