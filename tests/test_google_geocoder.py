import asyncio
import logging

import httpx
import pytest

from app.domain.geo import GeoPoint
from app.infrastructure.google_geocoder import GoogleGeocoder


def _transport(
    payload: object,
    *,
    status_code: int = 200,
    captured: list[httpx.Request] | None = None,
    error: Exception | None = None,
) -> httpx.MockTransport:
    async def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured.append(request)
        if error is not None:
            raise error
        return httpx.Response(status_code, json=payload)

    return httpx.MockTransport(handler)


def _result(location: str, latitude: float, longitude: float) -> dict[str, object]:
    return {
        "formatted_address": location,
        "geometry": {"location": {"lat": latitude, "lng": longitude}},
    }


def test_search_parses_and_limits_candidates() -> None:
    captured: list[httpx.Request] = []
    payload = {
        "status": "OK",
        "results": [_result(f"Place {i}", 35.0 + i, 139.0 + i) for i in range(6)],
    }
    geocoder = GoogleGeocoder("key", transport=_transport(payload, captured=captured))
    candidates = asyncio.run(geocoder.search("Tokyo"))

    assert len(candidates) == 5
    assert candidates[0].location == "Place 0"
    assert candidates[0].geo == GeoPoint(latitude=35.0, longitude=139.0)
    assert captured[0].url.params["address"] == "Tokyo"
    assert captured[0].url.params["key"] == "key"


def test_reverse_uses_zh_cn_language_and_returns_first_address() -> None:
    captured: list[httpx.Request] = []
    payload = {"status": "OK", "results": [_result("东京都涩谷区", 35.6762, 139.6503)]}
    geocoder = GoogleGeocoder("key", transport=_transport(payload, captured=captured))
    location = asyncio.run(geocoder.reverse(GeoPoint(latitude=35.6762, longitude=139.6503)))

    assert location == "东京都涩谷区"
    assert captured[0].url.params["latlng"] == "35.6762,139.6503"
    assert captured[0].url.params["language"] == "zh-CN"


def test_search_without_api_key_makes_no_request() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("request should not be sent")

    geocoder = GoogleGeocoder(None, transport=httpx.MockTransport(handler))
    assert asyncio.run(geocoder.search("Tokyo")) == []
    assert asyncio.run(geocoder.reverse(GeoPoint(latitude=35.0, longitude=139.0))) is None


def test_zero_results_degrades_to_empty() -> None:
    geocoder = GoogleGeocoder(
        "key", transport=_transport({"status": "ZERO_RESULTS", "results": []})
    )
    assert asyncio.run(geocoder.search("Nowhere")) == []
    assert asyncio.run(geocoder.reverse(GeoPoint(latitude=0.0, longitude=0.0))) is None


def test_http_failure_degrades_without_logging_api_key(caplog: pytest.LogCaptureFixture) -> None:
    transport = _transport({"error": "failed"}, status_code=500)
    geocoder = GoogleGeocoder("secret-key", transport=transport)
    with caplog.at_level(logging.WARNING):
        assert asyncio.run(geocoder.search("Tokyo")) == []
    assert "secret-key" not in caplog.text


def test_timeout_degrades_to_empty() -> None:
    transport = _transport({}, error=httpx.ReadTimeout("timeout"))
    geocoder = GoogleGeocoder("secret-key", transport=transport)
    assert asyncio.run(geocoder.search("Tokyo")) == []
    assert asyncio.run(geocoder.reverse(GeoPoint(latitude=35.0, longitude=139.0))) is None


def test_invalid_candidate_entries_are_skipped() -> None:
    payload = {
        "status": "OK",
        "results": [
            {"formatted_address": "Missing geometry"},
            _result("Valid", 35.0, 139.0),
            {
                "formatted_address": "Bad coordinates",
                "geometry": {"location": {"lat": 999, "lng": 139}},
            },
        ],
    }
    geocoder = GoogleGeocoder("key", transport=_transport(payload))
    candidates = asyncio.run(geocoder.search("Tokyo"))
    assert [candidate.location for candidate in candidates] == ["Valid"]
