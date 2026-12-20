from collections.abc import AsyncIterator

from app.infrastructure.r2_client import R2Client


class R2PhotoStorage:
    """R2-backed implementation of the photo storage contract."""

    def __init__(self, client: R2Client) -> None:
        self._client = client

    async def put_photo(self, key: str, content: bytes, content_type: str) -> None:
        await self._client.put(key, content, content_type)

    async def get_photo(self, key: str) -> tuple[AsyncIterator[bytes], str] | None:
        return await self._client.get_stream(key)

    async def read_photo(self, key: str) -> tuple[bytes, str] | None:
        return await self._client.get(key)

    async def read_photo_prefix(self, key: str, max_bytes: int) -> bytes | None:
        return await self._client.get_prefix(key, max_bytes)

    async def head_photo(self, key: str) -> tuple[int, str] | None:
        return await self._client.head(key)

    async def delete_photo(self, key: str) -> None:
        await self._client.delete(key)

    async def presign_get(self, key: str, expires_in: int) -> str:
        return await self._client.presign_get(key, expires_in)

    async def presign_put(self, key: str, content_type: str, expires_in: int) -> str:
        return await self._client.presign_put(key, content_type, expires_in)
