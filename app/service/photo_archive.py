import zipfile
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass

from app.domain.photo import Photo
from app.service.protocols.photo_storage import PhotoStorageProtocol

_KEY_ATTRS = {
    "original": "r2_key",
    "webp": "webp_key",
    "jpeg": "jpeg_key",
}

_FORMAT_EXTENSIONS = {
    "webp": ".webp",
    "jpeg": ".jpg",
}


@dataclass(frozen=True)
class ArchiveEntry:
    filename: str
    r2_key: str


def plan_archive_entries(photos: list[Photo], archive_format: str) -> list[ArchiveEntry]:
    """Resolve R2 keys and unique ZIP filenames for one download format."""
    return plan_download_entries(photos, [archive_format])


def plan_download_entries(photos: list[Photo], formats: Sequence[str]) -> list[ArchiveEntry]:
    """Plan per-photo, per-format download entries with fallback and name dedupe."""
    selected_formats = list(dict.fromkeys(formats)) or ["original"]
    for archive_format in selected_formats:
        if archive_format not in _KEY_ATTRS:
            raise ValueError(f"不支持的下载格式: {archive_format}")

    used_names: set[str] = set()
    entries: list[ArchiveEntry] = []
    for photo in photos:
        seen_keys: set[str] = set()
        for archive_format in selected_formats:
            key_attr = _KEY_ATTRS[archive_format]
            key = getattr(photo, key_attr)
            fallback = key is None
            if fallback:
                key = photo.r2_key
            if key in seen_keys:
                continue
            seen_keys.add(key)
            filename = _archive_filename(photo, archive_format, fallback)
            unique = _unique_filename(filename, photo, used_names)
            used_names.add(unique.lower())
            entries.append(ArchiveEntry(filename=unique, r2_key=key))
    return entries


def _archive_filename(photo: Photo, archive_format: str, fallback: bool) -> str:
    raw_name = photo.filename.replace("\\", "/").rsplit("/", 1)[-1].strip()
    name = raw_name or f"{photo.id}"
    if fallback or archive_format == "original":
        return name
    extension = _FORMAT_EXTENSIONS[archive_format]
    stem = name.rsplit(".", 1)[0] if "." in name else name
    return f"{stem}{extension}"


def _unique_filename(filename: str, photo: Photo, used_names: set[str]) -> str:
    if filename.lower() not in used_names:
        return filename
    if "." in filename:
        stem, extension = filename.rsplit(".", 1)
        extension = f".{extension}"
    else:
        stem, extension = filename, ""
    candidate = f"{stem}-{photo.id.hex[:8]}{extension}"
    counter = 1
    while candidate.lower() in used_names:
        candidate = f"{stem}-{photo.id.hex[:8]}-{counter}{extension}"
        counter += 1
    return candidate


class _UnseekableWriter:
    """Minimal write-only file object that buffers bytes for streaming yields."""

    def __init__(self) -> None:
        self._buffer = bytearray()

    def write(self, data: bytes, /) -> int:
        self._buffer.extend(data)
        return len(data)

    def flush(self) -> None:
        pass

    def close(self) -> None:
        pass

    def take(self) -> bytes:
        data = bytes(self._buffer)
        self._buffer.clear()
        return data


async def stream_zip(
    entries: list[ArchiveEntry],
    storage: PhotoStorageProtocol,
) -> AsyncIterator[bytes]:
    """Yield a ZIP archive incrementally while reading photo objects from storage."""
    writer = _UnseekableWriter()
    zip_file = zipfile.ZipFile(writer, mode="w", compression=zipfile.ZIP_DEFLATED, allowZip64=True)
    try:
        for entry in entries:
            result = await storage.get_photo(entry.r2_key)
            if result is None:
                continue
            chunks, _ = result
            info = zipfile.ZipInfo(filename=entry.filename)
            info.compress_type = zipfile.ZIP_DEFLATED
            with zip_file.open(info, "w") as target:
                async for chunk in chunks:
                    target.write(chunk)
                    if writer._buffer:
                        yield writer.take()
            if writer._buffer:
                yield writer.take()
    finally:
        zip_file.close()
    if writer._buffer:
        yield writer.take()
