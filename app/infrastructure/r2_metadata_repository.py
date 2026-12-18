import json

from app.domain.album import Album
from app.domain.photo import Photo
from app.infrastructure.r2_client import R2Client

_INDEX_CONTENT_TYPE = "application/json"
_INDEX_VERSION = 1


def serialize_album(album: Album) -> bytes:
    """Serialize an album into the JSON index payload stored in R2.

    Args:
        album: The album to serialize.

    Returns:
        UTF-8 encoded JSON bytes.
    """
    payload = {
        "version": _INDEX_VERSION,
        "photos": [photo.model_dump(mode="json") for photo in album.all()],
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def deserialize_album(content: bytes) -> Album:
    """Reconstruct an album from a JSON index payload.

    Args:
        content: UTF-8 encoded JSON bytes.

    Returns:
        The reconstructed album.
    """
    payload = json.loads(content.decode("utf-8"))
    version = payload.get("version")
    if version != _INDEX_VERSION:
        raise ValueError(f"不支持的元数据索引版本: {version!r}")
    photos = [Photo.model_validate(item) for item in payload["photos"]]
    return Album(photos)


class R2MetadataRepository:
    """R2-backed implementation of the metadata repository contract."""

    def __init__(self, client: R2Client, index_key: str) -> None:
        self._client = client
        self._index_key = index_key

    async def load(self) -> Album:
        result = await self._client.get(self._index_key)
        if result is None:
            return Album()
        content, _ = result
        return deserialize_album(content)

    async def save(self, album: Album) -> None:
        await self._client.put(self._index_key, serialize_album(album), _INDEX_CONTENT_TYPE)
