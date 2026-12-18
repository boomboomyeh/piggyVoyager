from dataclasses import dataclass
from typing import Protocol

from app.domain.image_format import ImageFormat


@dataclass(frozen=True)
class ConversionResult:
    """Encoded WebP preview and, for CR2 sources, a full-size JPEG."""

    webp: bytes
    jpeg: bytes | None = None


class ImageConverterProtocol(Protocol):
    """Contract for converting an original image into web-friendly variants."""

    def convert(self, content: bytes, image_format: ImageFormat) -> ConversionResult: ...
