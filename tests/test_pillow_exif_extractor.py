import io

import pillow_heif
import pytest
from PIL import ExifTags, Image

from app.domain.image_format import ImageFormat
from app.infrastructure.pillow_exif_extractor import PillowExifExtractor

pillow_heif.register_heif_opener()


def _image_with_gps(
    image_format: str,
    gps: dict[int, object],
) -> bytes:
    exif = Image.Exif()
    exif[ExifTags.IFD.GPSInfo] = gps
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, format=image_format, exif=exif)
    return buffer.getvalue()


def test_extract_jpeg_north_east() -> None:
    content = _image_with_gps("JPEG", {1: "N", 2: (35.0, 40.0, 0.0), 3: "E", 4: (139.0, 38.0, 0.0)})
    geo = PillowExifExtractor().extract(content, ImageFormat.JPEG)
    assert geo is not None
    assert geo.latitude == pytest.approx(35.666666, abs=1e-5)
    assert geo.longitude == pytest.approx(139.633333, abs=1e-5)


def test_extract_heif_south_west() -> None:
    content = _image_with_gps("HEIF", {1: "S", 2: (33.0, 52.0, 0.0), 3: "W", 4: (151.0, 12.0, 0.0)})
    geo = PillowExifExtractor().extract(content, ImageFormat.HEIF)
    assert geo is not None
    assert geo.latitude == pytest.approx(-33.866666, abs=1e-5)
    assert geo.longitude == pytest.approx(-151.2, abs=1e-5)


def test_extract_without_gps_returns_none() -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, format="JPEG")
    assert PillowExifExtractor().extract(buffer.getvalue(), ImageFormat.JPEG) is None


def test_extract_incomplete_or_invalid_gps_returns_none() -> None:
    extractor = PillowExifExtractor()
    incomplete = _image_with_gps("JPEG", {1: "N", 2: (35.0, 40.0, 0.0)})
    invalid_minutes = _image_with_gps(
        "JPEG",
        {1: "N", 2: (35.0, 60.0, 0.0), 3: "E", 4: (139.0, 38.0, 0.0)},
    )
    assert extractor.extract(incomplete, ImageFormat.JPEG) is None
    assert extractor.extract(invalid_minutes, ImageFormat.JPEG) is None


def test_extract_cr2_returns_none() -> None:
    assert PillowExifExtractor().extract(b"not decoded", ImageFormat.CR2) is None


def test_extract_invalid_bytes_returns_none() -> None:
    assert PillowExifExtractor().extract(b"not an image", ImageFormat.JPEG) is None
