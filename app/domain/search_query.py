from pydantic import BaseModel, ConfigDict

from app.domain.datetime_types import AwareDatetime
from app.domain.image_format import ImageFormat


class SearchQuery(BaseModel):
    """Filters for searching photos; all conditions combine with AND."""

    model_config = ConfigDict(frozen=True)

    keyword: str | None = None
    location: str | None = None
    location_exact: bool = False
    unplaced: bool = False
    start: AwareDatetime | None = None
    end: AwareDatetime | None = None
    source_format: ImageFormat | None = None
    favorite: bool | None = None
    hidden: bool = False
