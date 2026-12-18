from collections.abc import AsyncIterator
from typing import Protocol


class PhotoStorageProtocol(Protocol):
    """Contract for storing and retrieving photo binaries.

    ``get_photo`` returns a ``(chunks, content_type)`` tuple whose ``chunks``
    stream yields the photo bytes in pieces, or ``None`` when the key does not
    exist.
    """

    async def put_photo(self, key: str, content: bytes, content_type: str) -> None: ...

    async def get_photo(self, key: str) -> tuple[AsyncIterator[bytes], str] | None: ...

    async def read_photo(self, key: str) -> tuple[bytes, str] | None: ...

    async def read_photo_prefix(self, key: str, max_bytes: int) -> bytes | None: ...

    async def head_photo(self, key: str) -> tuple[int, str] | None: ...

    async def delete_photo(self, key: str) -> None: ...

    async def presign_get(self, key: str, expires_in: int) -> str: ...

    async def presign_put(self, key: str, content_type: str, expires_in: int) -> str: ...
