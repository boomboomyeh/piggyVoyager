import io

import pillow_heif
import rawpy
from PIL import Image, ImageOps

from app.config import Settings
from app.domain.image_format import ImageFormat
from app.service.protocols.image_converter import ConversionResult

pillow_heif.register_heif_opener()


class PillowImageConverter:
    """ImageConverterProtocol implementation backed by Pillow, rawpy and pillow-heif."""

    def __init__(self, settings: Settings) -> None:
        self._thumb_max_edge = settings.thumb_max_edge
        self._thumb_quality = settings.thumb_quality
        self._webp_max_edge = settings.webp_max_edge
        self._webp_quality = settings.webp_quality
        self._jpeg_quality = settings.jpeg_quality

    def convert(self, content: bytes, image_format: ImageFormat) -> ConversionResult:
        """Decode the original image and encode thumbnail/display WebP (and JPEG for CR2)."""
        image = _decode(content, image_format)
        jpeg = _encode_jpeg(image, self._jpeg_quality) if image_format is ImageFormat.CR2 else None
        thumb = _encode_webp(image, self._thumb_max_edge, self._thumb_quality)
        webp = _encode_webp(image, self._webp_max_edge, self._webp_quality)
        return ConversionResult(thumb=thumb, webp=webp, jpeg=jpeg)


def _decode(content: bytes, image_format: ImageFormat) -> Image.Image:
    decoder = _DECODERS.get(image_format, _decode_with_pillow)
    return decoder(content)


def _decode_with_pillow(content: bytes) -> Image.Image:
    with Image.open(io.BytesIO(content)) as image:
        image.load()
        return ImageOps.exif_transpose(image).copy()


def _decode_cr2(content: bytes) -> Image.Image:
    with rawpy.imread(io.BytesIO(content)) as raw:
        rgb = raw.postprocess(use_camera_wb=True, output_bps=8)
    return Image.fromarray(rgb)


_DECODERS = {
    ImageFormat.CR2: _decode_cr2,
}


def _to_webp_image(image: Image.Image) -> Image.Image:
    has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
    return image.convert("RGBA" if has_alpha else "RGB")


def _encode_webp(image: Image.Image, max_edge: int, quality: int) -> bytes:
    prepared = _to_webp_image(image)
    prepared.thumbnail((max_edge, max_edge), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    prepared.save(buffer, format="WEBP", quality=quality, method=4)
    return buffer.getvalue()


def _encode_jpeg(image: Image.Image, quality: int) -> bytes:
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=quality, optimize=True)
    return buffer.getvalue()
