import io
import logging
from typing import Any

import pillow_heif
from PIL import ExifTags, Image
from pydantic import ValidationError

from app.domain.geo import GeoPoint
from app.domain.image_format import ImageFormat

pillow_heif.register_heif_opener()

logger = logging.getLogger(__name__)

_GPS_IFD_TAG = ExifTags.IFD.GPSInfo
_GPS_LATITUDE_REF = 1
_GPS_LATITUDE = 2
_GPS_LONGITUDE_REF = 3
_GPS_LONGITUDE = 4


class PillowExifExtractor:
    """ExifExtractorProtocol implementation using Pillow and pillow-heif."""

    def extract(self, content: bytes, image_format: ImageFormat) -> GeoPoint | None:
        """Read GPS coordinates from image EXIF; return None when unavailable."""
        if image_format is ImageFormat.CR2:
            return None
        try:
            with Image.open(io.BytesIO(content)) as image:
                gps = image.getexif().get_ifd(_GPS_IFD_TAG)
        except Exception as exc:
            # Untrusted image metadata must never fail the conversion pipeline.
            logger.warning("Failed to read EXIF GPS: %s", exc)
            return None
        return _parse_gps(gps)


def _parse_gps(gps: dict[int, Any]) -> GeoPoint | None:
    if not gps:
        return None
    latitude = _parse_coordinate(
        gps.get(_GPS_LATITUDE),
        gps.get(_GPS_LATITUDE_REF),
        positive="N",
        negative="S",
    )
    longitude = _parse_coordinate(
        gps.get(_GPS_LONGITUDE),
        gps.get(_GPS_LONGITUDE_REF),
        positive="E",
        negative="W",
    )
    if latitude is None or longitude is None:
        return None
    try:
        return GeoPoint(latitude=latitude, longitude=longitude)
    except ValidationError:
        return None


def _parse_coordinate(
    raw_parts: object,
    raw_ref: object,
    *,
    positive: str,
    negative: str,
) -> float | None:
    parts = _dms_to_decimal(raw_parts)
    if parts is None:
        return None
    ref = _normalize_ref(raw_ref)
    if ref == positive:
        return parts
    if ref == negative:
        return -parts
    return None


def _dms_to_decimal(raw_parts: object) -> float | None:
    if not isinstance(raw_parts, (tuple, list)) or len(raw_parts) != 3:
        return None
    try:
        degrees, minutes, seconds = (float(part) for part in raw_parts)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    if degrees < 0 or minutes < 0 or seconds < 0:
        return None
    if minutes >= 60 or seconds >= 60:
        return None
    return degrees + minutes / 60 + seconds / 3600


def _normalize_ref(raw_ref: object) -> str:
    if isinstance(raw_ref, bytes):
        raw_ref = raw_ref.decode("ascii", errors="ignore")
    return str(raw_ref).strip().upper()
