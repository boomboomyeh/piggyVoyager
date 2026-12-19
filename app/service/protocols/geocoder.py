from typing import Protocol

from app.domain.geo import GeoPoint, GeoSearchCandidate


class GeocoderProtocol(Protocol):
    """Contract for address search and reverse geocoding."""

    async def search(self, query: str) -> list[GeoSearchCandidate]: ...

    async def reverse(self, geo: GeoPoint) -> str | None: ...
