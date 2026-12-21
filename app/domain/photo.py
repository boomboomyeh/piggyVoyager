from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.datetime_types import AwareDatetime
from app.domain.geo import GeoPoint, LocationSource
from app.domain.image_format import ImageFormat

ProcessingStatus = Literal["pending", "processing", "ready", "failed"]


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Photo(BaseModel):
    """Immutable snapshot of a single photo's metadata."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    r2_key: str
    filename: str
    location: str | None = None
    geo: GeoPoint | None = None
    location_source: LocationSource | None = None
    tags: list[str] = Field(default_factory=list)
    caption: str = ""
    favorite: bool = False
    hidden: bool = False
    created_at: AwareDatetime = Field(default_factory=_utc_now)
    updated_at: AwareDatetime = Field(default_factory=_utc_now)
    source_format: ImageFormat | None = None
    thumb_key: str | None = None
    webp_key: str | None = None
    jpeg_key: str | None = None
    processing_status: ProcessingStatus = "ready"
    processing_error: str | None = None
