import pytest

from app.domain.image_format import (
    ImageFormat,
    ImageTooLargeError,
    UnsupportedImageFormatError,
    detect_image_format,
    format_from_filename,
    validate_upload,
)
from tests.helpers import make_image_bytes


def test_detect_common_formats() -> None:
    assert detect_image_format(make_image_bytes("JPEG")) is ImageFormat.JPEG
    assert detect_image_format(make_image_bytes("PNG")) is ImageFormat.PNG
    assert detect_image_format(make_image_bytes("WEBP")) is ImageFormat.WEBP


def test_detect_cr2_and_heif_by_magic() -> None:
    cr2 = b"II*\x00" + b"\x10\x00\x00\x00" + b"CR\x02\x00" + b"\x00" * 16
    assert detect_image_format(cr2) is ImageFormat.CR2
    heif = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 16
    assert detect_image_format(heif) is ImageFormat.HEIF


def test_detect_rejects_unknown() -> None:
    assert detect_image_format(b"hello world") is None


def test_validate_upload_returns_format() -> None:
    image = make_image_bytes("PNG")
    assert validate_upload(image, max_upload_bytes=1024) is ImageFormat.PNG


def test_validate_upload_rejects_large() -> None:
    with pytest.raises(ImageTooLargeError):
        validate_upload(make_image_bytes("JPEG"), max_upload_bytes=4)


def test_validate_upload_rejects_unsupported() -> None:
    with pytest.raises(UnsupportedImageFormatError):
        validate_upload(b"not an image", max_upload_bytes=1024)


def test_format_extension_and_content_type() -> None:
    assert ImageFormat.JPEG.extension == "jpg"
    assert ImageFormat.HEIF.extension == "heic"
    assert ImageFormat.CR2.content_type == "image/x-canon-cr2"


def test_format_from_filename() -> None:
    assert format_from_filename("IMG_001.CR2") is ImageFormat.CR2
    assert format_from_filename("photo.jpeg") is ImageFormat.JPEG
    assert format_from_filename("photo.HEIC") is ImageFormat.HEIF
    assert format_from_filename("photo.gif") is None
    assert format_from_filename("noext") is None
