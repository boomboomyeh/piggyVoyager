import asyncio
from collections import OrderedDict
from collections.abc import AsyncIterator
from time import monotonic
from typing import Any

import aioboto3
from botocore.exceptions import ClientError

from app.config import Settings

_MISSING_KEY_CODES = {"NoSuchKey", "NotFound", "404"}
_READ_CHUNK_SIZE = 64 * 1024
_PRESIGN_SAFETY_MARGIN_SECONDS = 300


class R2Client:
    """Async client for Cloudflare R2 through its S3-compatible API."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._session = aioboto3.Session()
        self._client_lock = asyncio.Lock()
        self._s3_context: Any | None = None
        self._s3_client: Any | None = None
        self._presigned_get_cache: OrderedDict[tuple[str, int], tuple[str, float]] = OrderedDict()

    async def close(self) -> None:
        """Close the shared S3 client when the application shuts down."""
        async with self._client_lock:
            context = self._s3_context
            self._s3_context = None
            self._s3_client = None
        if context is not None:
            await context.__aexit__(None, None, None)

    async def put(self, key: str, content: bytes, content_type: str) -> None:
        s3 = await self._get_client()
        await s3.put_object(
            Bucket=self._settings.r2_bucket_name,
            Key=key,
            Body=content,
            ContentType=content_type,
        )

    async def delete(self, key: str) -> None:
        s3 = await self._get_client()
        await s3.delete_object(Bucket=self._settings.r2_bucket_name, Key=key)

    async def head(self, key: str) -> tuple[int, str] | None:
        s3 = await self._get_client()
        try:
            response = await s3.head_object(Bucket=self._settings.r2_bucket_name, Key=key)
        except ClientError as exc:
            if _is_missing_key(exc):
                return None
            raise
        content_type = response.get("ContentType", "application/octet-stream")
        return int(response["ContentLength"]), str(content_type)

    async def get_prefix(self, key: str, max_bytes: int) -> bytes | None:
        if max_bytes <= 0:
            return b""
        s3 = await self._get_client()
        try:
            response = await s3.get_object(
                Bucket=self._settings.r2_bucket_name,
                Key=key,
                Range=f"bytes=0-{max_bytes - 1}",
            )
        except ClientError as exc:
            if _is_missing_key(exc):
                return None
            raise
        return await response["Body"].read()

    async def presign_get(self, key: str, expires_in: int) -> str:
        cache_key = (key, expires_in)
        now = monotonic()
        cached = self._presigned_get_cache.get(cache_key)
        if cached is not None:
            url, expires_at = cached
            if now < expires_at:
                self._presigned_get_cache.move_to_end(cache_key)
                return url
            self._presigned_get_cache.pop(cache_key, None)

        cache_ttl = self._presign_cache_ttl(expires_in)
        params: dict[str, Any] = {
            "Bucket": self._settings.r2_bucket_name,
            "Key": key,
        }
        if cache_ttl > 0:
            params["ResponseCacheControl"] = f"private, max-age={cache_ttl}"
        s3 = await self._get_client()
        url = str(
            await s3.generate_presigned_url(
                "get_object",
                Params=params,
                ExpiresIn=expires_in,
            )
        )
        if cache_ttl > 0:
            self._presigned_get_cache[cache_key] = (url, now + cache_ttl)
            self._presigned_get_cache.move_to_end(cache_key)
            while len(self._presigned_get_cache) > self._settings.presigned_url_cache_max_entries:
                self._presigned_get_cache.popitem(last=False)
        return url

    async def presign_put(self, key: str, content_type: str, expires_in: int) -> str:
        s3 = await self._get_client()
        url = await s3.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": self._settings.r2_bucket_name,
                "Key": key,
                "ContentType": content_type,
            },
            ExpiresIn=expires_in,
        )
        return str(url)

    async def get(self, key: str) -> tuple[bytes, str] | None:
        s3 = await self._get_client()
        try:
            response = await s3.get_object(Bucket=self._settings.r2_bucket_name, Key=key)
        except ClientError as exc:
            if _is_missing_key(exc):
                return None
            raise
        content = await response["Body"].read()
        content_type = response.get("ContentType", "application/octet-stream")
        return content, content_type

    async def get_stream(self, key: str) -> tuple[AsyncIterator[bytes], str] | None:
        s3 = await self._get_client()
        try:
            response = await s3.get_object(Bucket=self._settings.r2_bucket_name, Key=key)
        except ClientError as exc:
            if _is_missing_key(exc):
                return None
            raise

        body = response["Body"]
        content_type: str = response.get("ContentType", "application/octet-stream")

        async def _chunks() -> AsyncIterator[bytes]:
            try:
                while chunk := await body.read(_READ_CHUNK_SIZE):
                    yield chunk
            finally:
                body.close()

        return _chunks(), content_type

    async def _get_client(self) -> Any:
        if self._s3_client is not None:
            return self._s3_client
        async with self._client_lock:
            if self._s3_client is None:
                context = self._session.client(
                    "s3",
                    endpoint_url=self._settings.r2_endpoint,
                    aws_access_key_id=self._settings.r2_access_key_id,
                    aws_secret_access_key=self._settings.r2_secret_access_key,
                    region_name="auto",
                )
                self._s3_client = await context.__aenter__()
                self._s3_context = context
        return self._s3_client

    def _presign_cache_ttl(self, expires_in: int) -> int:
        margin = min(_PRESIGN_SAFETY_MARGIN_SECONDS, max(0, expires_in // 4))
        remaining = max(0, expires_in - margin)
        return min(self._settings.presigned_url_cache_ttl_seconds, remaining)


def _is_missing_key(exc: ClientError) -> bool:
    return exc.response["Error"]["Code"] in _MISSING_KEY_CODES
