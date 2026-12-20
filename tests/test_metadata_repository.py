import asyncio
import json
from datetime import UTC, datetime
from uuid import UUID

import pytest

from app.domain.album import Album
from app.domain.geo import GeoPoint
from app.domain.photo import Photo
from app.infrastructure.r2_metadata_repository import (
    R2MetadataRepository,
    deserialize_album,
    serialize_album,
)
from tests.helpers import FakeR2Client

_PHOTO_ID = UUID("12345678-1234-5678-1234-567812345678")


def _photo() -> Photo:
    return Photo(
        id=_PHOTO_ID,
        r2_key="photos/2024/08/abc.jpg",
        filename="IMG_1234.jpg",
        created_at=datetime(2024, 8, 15, 10, 30, tzinfo=UTC),
        location="Tokyo",
        geo=GeoPoint(latitude=35.6762, longitude=139.6503),
        location_source="exif",
        tags=["trip", "food"],
        caption="ramen",
    )


def test_serialize_round_trip() -> None:
    album = Album([_photo()])
    assert deserialize_album(serialize_album(album)).all() == album.all()


def test_serialize_empty_album_round_trip() -> None:
    assert deserialize_album(serialize_album(Album())).all() == []


def test_serialize_preserves_none_fields() -> None:
    photo = Photo(id=_PHOTO_ID, r2_key="k", filename="f.jpg")
    album = Album([photo])
    (got,) = deserialize_album(serialize_album(album)).all()
    assert got.location is None
    assert got.geo is None
    assert got.location_source is None
    assert got.tags == []


def test_deserialize_legacy_photo_without_geo_fields() -> None:
    payload = json.dumps(
        {
            "version": 1,
            "photos": [
                {
                    "id": str(_PHOTO_ID),
                    "r2_key": "photos/2024/08/abc.jpg",
                    "filename": "old.jpg",
                    "tags": [],
                    "caption": "",
                }
            ],
        }
    ).encode()
    (photo,) = deserialize_album(payload).all()
    assert photo.geo is None
    assert photo.location_source is None
    assert photo.favorite is False


def test_load_missing_index_returns_empty_album() -> None:
    repo = R2MetadataRepository(FakeR2Client(), "index.json")
    assert asyncio.run(repo.load()).all() == []


def test_save_writes_serialized_index() -> None:
    client = FakeR2Client()
    repo = R2MetadataRepository(client, "index.json")
    album = Album([_photo()])
    asyncio.run(repo.save(album))
    assert client.objects["index.json"][0] == serialize_album(album)
    assert client.objects["index.json"][1] == "application/json"


def test_deserialize_rejects_unknown_version() -> None:
    payload = json.dumps({"version": 2, "photos": []}).encode()
    with pytest.raises(ValueError, match="不支持的元数据索引版本"):
        deserialize_album(payload)


def test_deserialize_rejects_missing_version() -> None:
    payload = json.dumps({"photos": []}).encode()
    with pytest.raises(ValueError, match="不支持的元数据索引版本"):
        deserialize_album(payload)
