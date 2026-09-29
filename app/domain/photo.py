from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Photo(BaseModel):
    """Immutable snapshot of a single photo's metadata."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    r2_key: str
    filename: str
    taken_at: datetime | None = None
    location: str | None = None
    tags: list[str] = Field(default_factory=list)
    caption: str = ""
    created_at: datetime = Field(default_factory=_utc_now)
    updated_at: datetime = Field(default_factory=_utc_now)
