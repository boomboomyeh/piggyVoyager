from typing import Protocol

from app.domain.geo import GeoPoint
from app.domain.image_format import ImageFormat


class ExifExtractorProtocol(Protocol):
    """Contract for extracting GPS coordinates from an original image."""

    def extract(self, content: bytes, image_format: ImageFormat) -> GeoPoint | None: ...
