import io
from collections.abc import AsyncIterator

from PIL import Image

from app.config import Settings
from app.domain.geo import GeoPoint, GeoSearchCandidate
from app.infrastructure.r2_client import R2Client


class FakeR2Client(R2Client):
    """In-memory R2Client double for tests."""

    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.puts: list[tuple[str, bytes, str]] = []
        self.deleted: list[str] = []

    async def put(self, key: str, content: bytes, content_type: str) -> None:
        self.puts.append((key, content, content_type))
        self.objects[key] = (content, content_type)

    async def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.objects.pop(key, None)

    async def get(self, key: str) -> tuple[bytes, str] | None:
        return self.objects.get(key)

    async def get_stream(self, key: str) -> tuple[AsyncIterator[bytes], str] | None:
        result = self.objects.get(key)
        if result is None:
            return None
        content, content_type = result

        async def _chunks() -> AsyncIterator[bytes]:
            yield content

        return _chunks(), content_type

    async def read_photo(self, key: str) -> tuple[bytes, str] | None:
        return self.objects.get(key)

    async def get_prefix(self, key: str, max_bytes: int) -> bytes | None:
        result = self.objects.get(key)
        if result is None:
            return None
        return result[0][:max_bytes]

    async def head(self, key: str) -> tuple[int, str] | None:
        result = self.objects.get(key)
        if result is None:
            return None
        content, content_type = result
        return len(content), content_type

    async def presign_get(self, key: str, expires_in: int) -> str:
        return f"https://fake-r2.example/{key}?X-Amz-Expires={expires_in}"

    async def presign_put(self, key: str, content_type: str, expires_in: int) -> str:
        return f"https://fake-r2.example/{key}?upload={content_type}&X-Amz-Expires={expires_in}"


class FakeGeocoder:
    """In-memory GeocoderProtocol double for tests."""

    def __init__(
        self,
        *,
        search_results: list[GeoSearchCandidate] | None = None,
        reverse_result: str | None = "Tokyo",
        fail: bool = False,
    ) -> None:
        self.search_results = search_results
        self.reverse_result = reverse_result
        self._fail = fail
        self.queries: list[str] = []
        self.reverse_points: list[GeoPoint] = []

    async def search(self, query: str) -> list[GeoSearchCandidate]:
        self.queries.append(query)
        if self._fail:
            raise RuntimeError("search failed")
        if self.search_results is not None:
            return self.search_results
        return [
            GeoSearchCandidate(
                location="Tokyo",
                geo=GeoPoint(latitude=35.6762, longitude=139.6503),
            )
        ]

    async def reverse(self, geo: GeoPoint) -> str | None:
        self.reverse_points.append(geo)
        if self._fail:
            raise RuntimeError("reverse failed")
        return self.reverse_result


async def collect_stream(stream: AsyncIterator[bytes]) -> bytes:
    return b"".join([chunk async for chunk in stream])


def make_image_bytes(
    image_format: str = "JPEG",
    size: tuple[int, int] = (4, 4),
    color: tuple[int, int, int] = (240, 120, 160),
) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format=image_format)
    return buffer.getvalue()


def make_settings(
    *,
    max_upload_bytes: int = 50 * 1024 * 1024,
    thumb_max_edge: int = 480,
    thumb_quality: int = 75,
    webp_max_edge: int = 2048,
    webp_quality: int = 82,
    jpeg_quality: int = 92,
    presigned_url_expires_seconds: int = 3600,
    presigned_url_cache_ttl_seconds: int = 1800,
    presigned_url_cache_max_entries: int = 4096,
    google_maps_api_key: str | None = None,
    google_geocoding_api_key: str | None = None,
    google_geocoding_timeout_seconds: float = 5.0,
    totp_secret: str | None = None,
    totp_pending_max_age_seconds: int = 300,
) -> Settings:
    return Settings(
        r2_account_id="account",
        r2_access_key_id="access",
        r2_secret_access_key="secret",
        r2_bucket_name="bucket",
        auth_password="pw",
        session_secret_key="session-secret",
        max_upload_bytes=max_upload_bytes,
        thumb_max_edge=thumb_max_edge,
        thumb_quality=thumb_quality,
        webp_max_edge=webp_max_edge,
        webp_quality=webp_quality,
        jpeg_quality=jpeg_quality,
        presigned_url_expires_seconds=presigned_url_expires_seconds,
        presigned_url_cache_ttl_seconds=presigned_url_cache_ttl_seconds,
        presigned_url_cache_max_entries=presigned_url_cache_max_entries,
        google_maps_api_key=google_maps_api_key,
        google_geocoding_api_key=google_geocoding_api_key,
        google_geocoding_timeout_seconds=google_geocoding_timeout_seconds,
        totp_secret=totp_secret,
        totp_pending_max_age_seconds=totp_pending_max_age_seconds,
    )
