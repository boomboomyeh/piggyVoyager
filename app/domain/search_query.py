from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SearchQuery(BaseModel):
    """Filters for searching photos; all conditions combine with AND."""

    model_config = ConfigDict(frozen=True)

    keyword: str | None = None
    location: str | None = None
    start: datetime | None = None
    end: datetime | None = None
