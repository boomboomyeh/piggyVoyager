import logging
from typing import Any, TypeGuard

import httpx
from pydantic import ValidationError

from app.domain.geo import GeoPoint, GeoSearchCandidate

logger = logging.getLogger(__name__)

_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
_MAX_SEARCH_RESULTS = 5


class GoogleGeocoder:
    """GeocoderProtocol implementation backed by the Google Geocoding API."""

    def __init__(
        self,
        api_key: str | None,
        timeout_seconds: float = 5.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._timeout = httpx.Timeout(timeout_seconds)
        self._transport = transport
        self._warned_missing_key = False

    async def search(self, query: str) -> list[GeoSearchCandidate]:
        results = await self._geocode({"address": query})
        candidates: list[GeoSearchCandidate] = []
        for item in results[:_MAX_SEARCH_RESULTS]:
            candidate = _parse_candidate(item)
            if candidate is not None:
                candidates.append(candidate)
        return candidates

    async def reverse(self, geo: GeoPoint) -> str | None:
        results = await self._geocode(
            {
                "latlng": f"{geo.latitude},{geo.longitude}",
                "language": "zh-CN",
            }
        )
        if not results:
            return None
        address = results[0].get("formatted_address")
        if isinstance(address, str) and address:
            return address
        return None

    async def _geocode(self, params: dict[str, str]) -> list[dict[str, Any]]:
        if not self._api_key:
            if not self._warned_missing_key:
                logger.warning(
                    "GOOGLE_GEOCODING_API_KEY is not configured; geocoding requests "
                    "will return empty results"
                )
                self._warned_missing_key = True
            return []
        request_params = {**params, "key": self._api_key}
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.get(_GEOCODE_URL, params=request_params)
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            # Do not log the exception text: it may include the API key in the URL.
            logger.warning("Google Geocoding request failed: %s", type(exc).__name__)
            return []
        if not isinstance(payload, dict):
            return []
        status = payload.get("status")
        if status != "OK":
            if status != "ZERO_RESULTS":
                logger.warning("Google Geocoding returned status %s", status)
            return []
        results = payload.get("results")
        if not isinstance(results, list):
            return []
        return [item for item in results if isinstance(item, dict)]


def _parse_candidate(item: dict[str, Any]) -> GeoSearchCandidate | None:
    location = item.get("formatted_address")
    geometry = item.get("geometry")
    if not isinstance(location, str) or not location or not isinstance(geometry, dict):
        return None
    point = geometry.get("location")
    if not isinstance(point, dict):
        return None
    latitude = point.get("lat")
    longitude = point.get("lng")
    if not _is_number(latitude) or not _is_number(longitude):
        return None
    try:
        return GeoSearchCandidate(
            location=location,
            geo=GeoPoint(latitude=float(latitude), longitude=float(longitude)),
        )
    except ValidationError:
        return None


def _is_number(value: object) -> TypeGuard[int | float]:
    return isinstance(value, int | float) and not isinstance(value, bool)
