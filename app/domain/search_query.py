from pydantic import BaseModel, ConfigDict

from app.domain.datetime_types import AwareDatetime


class SearchQuery(BaseModel):
    """Filters for searching photos; all conditions combine with AND."""

    model_config = ConfigDict(frozen=True)

    keyword: str | None = None
    location: str | None = None
    start: AwareDatetime | None = None
    end: AwareDatetime | None = None
