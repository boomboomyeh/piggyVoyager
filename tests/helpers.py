from collections.abc import AsyncIterator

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


async def collect_stream(stream: AsyncIterator[bytes]) -> bytes:
    return b"".join([chunk async for chunk in stream])
