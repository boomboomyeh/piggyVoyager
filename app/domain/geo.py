from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

LocationSource = Literal["exif", "map", "manual"]
EditableLocationSource = Literal["map", "manual"]


class GeoPoint(BaseModel):
    """Geographic coordinates with latitude/longitude bounds validation."""

    model_config = ConfigDict(frozen=True, allow_inf_nan=False)

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class GeoSearchCandidate(BaseModel):
    """A geocoded place with a formatted address and coordinates."""

    model_config = ConfigDict(frozen=True)

    location: str
    geo: GeoPoint
