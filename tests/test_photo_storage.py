import asyncio

from app.infrastructure.r2_photo_storage import R2PhotoStorage
from tests.helpers import FakeR2Client, collect_stream


def test_get_photo_returns_none_for_missing_key() -> None:
    storage = R2PhotoStorage(FakeR2Client())
    assert asyncio.run(storage.get_photo("missing")) is None


def test_get_photo_returns_content_and_type() -> None:
    client = FakeR2Client()
    client.objects["k"] = (b"data", "image/jpeg")
    storage = R2PhotoStorage(client)
    result = asyncio.run(storage.get_photo("k"))
    assert result is not None
    stream, content_type = result
    assert content_type == "image/jpeg"
    assert asyncio.run(collect_stream(stream)) == b"data"


def test_put_photo_stores_content() -> None:
    client = FakeR2Client()
    storage = R2PhotoStorage(client)
    asyncio.run(storage.put_photo("k", b"data", "image/jpeg"))
    assert client.objects["k"] == (b"data", "image/jpeg")
    assert client.puts == [("k", b"data", "image/jpeg")]


def test_delete_photo_removes_content() -> None:
    client = FakeR2Client()
    client.objects["k"] = (b"data", "image/jpeg")
    storage = R2PhotoStorage(client)
    asyncio.run(storage.delete_photo("k"))
    assert "k" not in client.objects
    assert client.deleted == ["k"]


def test_read_photo_returns_bytes() -> None:
    client = FakeR2Client()
    client.objects["k"] = (b"data", "image/jpeg")
    storage = R2PhotoStorage(client)
    assert asyncio.run(storage.read_photo("k")) == (b"data", "image/jpeg")
    assert asyncio.run(storage.read_photo("missing")) is None
