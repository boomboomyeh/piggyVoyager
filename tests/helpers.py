from app.infrastructure.r2_client import R2Client


class FakeR2Client(R2Client):
    """In-memory R2Client double for tests."""

    def __init__(self) -> None:
        self.objects: dict[str, tuple[bytes, str]] = {}
        self.puts: list[tuple[str, bytes, str]] = []

    async def put(self, key: str, content: bytes, content_type: str) -> None:
        self.puts.append((key, content, content_type))
        self.objects[key] = (content, content_type)

    async def get(self, key: str) -> tuple[bytes, str] | None:
        return self.objects.get(key)
