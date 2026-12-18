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

    async def delete_photo(self, key: str) -> None:
        await self._client.delete(key)
