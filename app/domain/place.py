from pydantic import BaseModel, ConfigDict, Field

from app.domain.datetime_types import AwareDatetime
from app.domain.geo import GeoPoint
from app.domain.photo import Photo


class PlaceSummary(BaseModel):
    """Aggregated view of photos sharing one location."""

    model_config = ConfigDict(frozen=True)

    location: str | None = None
    photo_count: int = Field(ge=1)
    geo: GeoPoint | None = None
    start_at: AwareDatetime | None = None
    end_at: AwareDatetime | None = None
    cover: Photo | None = None
