from typing import Any

import aioboto3
from botocore.exceptions import ClientError

from app.config import Settings

_MISSING_KEY_CODES = {"NoSuchKey", "NotFound", "404"}


class R2Client:
    """Async client for Cloudflare R2 through its S3-compatible API."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._session = aioboto3.Session()

    async def put(self, key: str, content: bytes, content_type: str) -> None:
        async with self._client() as s3:
            await s3.put_object(
                Bucket=self._settings.r2_bucket_name,
                Key=key,
                Body=content,
                ContentType=content_type,
            )

    async def get(self, key: str) -> tuple[bytes, str] | None:
        async with self._client() as s3:
            try:
                response = await s3.get_object(Bucket=self._settings.r2_bucket_name, Key=key)
            except ClientError as exc:
                if exc.response["Error"]["Code"] in _MISSING_KEY_CODES:
                    return None
                raise
            content = await response["Body"].read()
            content_type = response.get("ContentType", "application/octet-stream")
            return content, content_type

    def _client(self) -> Any:
        return self._session.client(
            "s3",
            endpoint_url=self._settings.r2_endpoint,
            aws_access_key_id=self._settings.r2_access_key_id,
            aws_secret_access_key=self._settings.r2_secret_access_key,
            region_name="auto",
        )
