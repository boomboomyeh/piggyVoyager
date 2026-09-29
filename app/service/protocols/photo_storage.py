from typing import Protocol


class PhotoStorageProtocol(Protocol):
    """Contract for storing and retrieving photo binaries.

    ``get_photo`` returns a ``(content, content_type)`` tuple, or ``None`` when
    the key does not exist.
    """

    async def put_photo(self, key: str, content: bytes, content_type: str) -> None: ...

    async def get_photo(self, key: str) -> tuple[bytes, str] | None: ...
