from app.domain.geo import GeoPoint, GeoSearchCandidate
from app.service.protocols.geocoder import GeocoderProtocol


class GeoService:
    """Application service for address search and reverse geocoding."""

    def __init__(self, geocoder: GeocoderProtocol) -> None:
        self._geocoder = geocoder

    async def search(self, query: str) -> list[GeoSearchCandidate]:
        """Search places matching a free-form address query."""
        return await self._geocoder.search(query)

    async def reverse(self, geo: GeoPoint) -> str | None:
        """Return a human-readable location for coordinates, or None."""
        return await self._geocoder.reverse(geo)
