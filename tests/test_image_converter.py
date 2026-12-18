import io

import numpy as np
import pytest
from PIL import Image

from app.domain.image_format import ImageFormat
from app.infrastructure.pillow_image_converter import PillowImageConverter
from tests.helpers import make_image_bytes, make_settings


def _open(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data))
    image.load()
    return image


def test_convert_jpeg_to_webp_and_resizes() -> None:
    converter = PillowImageConverter(make_settings(thumb_max_edge=10, webp_max_edge=20))
    result = converter.convert(make_image_bytes("JPEG", size=(100, 50)), ImageFormat.JPEG)
    assert result.jpeg is None
    with _open(result.thumb) as thumb:
        assert thumb.format == "WEBP"
        assert thumb.size == (10, 5)
    with _open(result.webp) as image:
        assert image.format == "WEBP"
        assert image.size == (20, 10)


def test_convert_png_preserves_alpha_in_webp() -> None:
    buffer = io.BytesIO()
    Image.new("RGBA", (8, 8), (255, 0, 0, 128)).save(buffer, format="PNG")
    converter = PillowImageConverter(make_settings())
    result = converter.convert(buffer.getvalue(), ImageFormat.PNG)
    with _open(result.webp) as image:
        assert image.format == "WEBP"
        assert image.mode == "RGBA"


def test_convert_webp_and_heif() -> None:
    converter = PillowImageConverter(make_settings())
    webp_result = converter.convert(make_image_bytes("WEBP"), ImageFormat.WEBP)
    assert _open(webp_result.webp).format == "WEBP"

    heif_bytes = make_image_bytes("HEIF")
    heif_result = converter.convert(heif_bytes, ImageFormat.HEIF)
    assert _open(heif_result.webp).format == "WEBP"
    assert heif_result.jpeg is None


class _FakeRaw:
    def __enter__(self) -> "_FakeRaw":
        return self

    def __exit__(self, *_args: object) -> bool:
        return False

    def postprocess(self, **_kwargs: object) -> np.ndarray:
        return np.zeros((4, 6, 3), dtype=np.uint8)


def test_convert_cr2_produces_jpeg_and_webp(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.infrastructure.pillow_image_converter.rawpy.imread",
        lambda _content: _FakeRaw(),
    )
    converter = PillowImageConverter(make_settings())
    cr2 = b"II*\x00\x10\x00\x00\x00CR\x02\x00" + b"\x00" * 16
    result = converter.convert(cr2, ImageFormat.CR2)
    assert result.jpeg is not None
    with _open(result.jpeg) as jpeg_image:
        assert jpeg_image.format == "JPEG"
        assert jpeg_image.size == (6, 4)
    with _open(result.webp) as webp_image:
        assert webp_image.format == "WEBP"
