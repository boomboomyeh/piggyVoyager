from typing import Protocol

from app.domain.album import Album


class MetadataRepositoryProtocol(Protocol):
    """Contract for loading and saving the photo metadata index."""

    async def load(self) -> Album: ...

    async def save(self, album: Album) -> None: ...
