import asyncio
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest

from app.infrastructure.r2_client import R2Client
from tests.helpers import collect_stream, make_settings


class _FakeBody:
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = list(chunks)
        self.closed = False

    async def read(self, _size: int) -> bytes:
        return self._chunks.pop(0) if self._chunks else b""

    def close(self) -> None:
        self.closed = True


class _FakeS3:
    def __init__(self) -> None:
        self.presign_calls: list[tuple[str, dict[str, Any], int]] = []
        self.put_calls: list[dict[str, Any]] = []
        self.body = _FakeBody([b"abc", b"def"])

    async def generate_presigned_url(
        self,
        operation_name: str,
        *,
        Params: dict[str, Any],
        ExpiresIn: int,
    ) -> str:
        self.presign_calls.append((operation_name, dict(Params), ExpiresIn))
        return f"https://fake-r2.example/{Params['Key']}?call={len(self.presign_calls)}"

    async def put_object(self, **kwargs: Any) -> None:
        self.put_calls.append(kwargs)

    async def get_object(self, **_kwargs: Any) -> dict[str, Any]:
        return {"Body": self.body, "ContentType": "image/jpeg"}


class _FakeContext:
    def __init__(self, s3: _FakeS3) -> None:
        self._s3 = s3
        self.exits = 0

    async def __aenter__(self) -> _FakeS3:
        await asyncio.sleep(0)
        return self._s3

    async def __aexit__(self, *_args: object) -> None:
        self.exits += 1


class _FakeSession:
    def __init__(self) -> None:
        self.s3 = _FakeS3()
        self.client_calls = 0
        self.contexts: list[_FakeContext] = []

    def client(self, *_args: object, **_kwargs: object) -> _FakeContext:
        self.client_calls += 1
        context = _FakeContext(self.s3)
        self.contexts.append(context)
        return context


def test_presign_get_builds_path_style_signed_url() -> None:
    async def run() -> str:
        client = R2Client(make_settings())
        try:
            return await client.presign_get("photos/2024/08/a.jpg", 120)
        finally:
            await client.close()

    url = asyncio.run(run())
    assert url.startswith("https://account.r2.cloudflarestorage.com/bucket/photos/2024/08/a.jpg?")
    assert "X-Amz-Expires=120" in url
    assert "X-Amz-Signature=" in url
    query = parse_qs(urlparse(url).query)
    assert query["response-cache-control"] == ["private, max-age=90"]


def test_presign_put_signs_content_type() -> None:
    async def run() -> str:
        client = R2Client(make_settings())
        try:
            return await client.presign_put("photos/2024/08/b.jpg", "image/jpeg", 60)
        finally:
            await client.close()

    url = asyncio.run(run())
    assert url.startswith("https://account.r2.cloudflarestorage.com/bucket/photos/2024/08/b.jpg?")
    assert "X-Amz-Expires=60" in url
    assert "content-type%3Bhost" in url


def test_presign_get_reuses_cached_url_per_key_and_expiry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = R2Client(make_settings())
    fake_s3 = _FakeS3()

    async def fake_get_client() -> _FakeS3:
        return fake_s3

    monkeypatch.setattr(client, "_get_client", fake_get_client)

    async def run() -> tuple[str, str, str, str]:
        first = await client.presign_get("a.jpg", 3600)
        second = await client.presign_get("a.jpg", 3600)
        other_expiry = await client.presign_get("a.jpg", 120)
        other_key = await client.presign_get("b.jpg", 3600)
        return first, second, other_expiry, other_key

    first, second, other_expiry, other_key = asyncio.run(run())
    assert first == second
    assert other_expiry != first
    assert other_key != first
    assert len(fake_s3.presign_calls) == 3
    assert fake_s3.presign_calls[0][1]["ResponseCacheControl"] == "private, max-age=1800"
    assert fake_s3.presign_calls[2][1]["ResponseCacheControl"] == "private, max-age=1800"


def test_presign_get_cache_expires_after_ttl(monkeypatch: pytest.MonkeyPatch) -> None:
    client = R2Client(make_settings(presigned_url_cache_ttl_seconds=30))
    fake_s3 = _FakeS3()
    times = iter([100.0, 129.0, 130.0])
    monkeypatch.setattr("app.infrastructure.r2_client.monotonic", lambda: next(times))

    async def fake_get_client() -> _FakeS3:
        return fake_s3

    monkeypatch.setattr(client, "_get_client", fake_get_client)

    async def run() -> tuple[str, str, str]:
        first = await client.presign_get("a.jpg", 3600)
        second = await client.presign_get("a.jpg", 3600)
        third = await client.presign_get("a.jpg", 3600)
        return first, second, third

    first, second, third = asyncio.run(run())
    assert first == second
    assert third != first
    assert len(fake_s3.presign_calls) == 2


def test_presign_get_cache_evicts_least_recently_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = R2Client(make_settings(presigned_url_cache_max_entries=2))
    fake_s3 = _FakeS3()

    async def fake_get_client() -> _FakeS3:
        return fake_s3

    monkeypatch.setattr(client, "_get_client", fake_get_client)

    async def run() -> tuple[str, str, str, str, str]:
        first_a = await client.presign_get("a.jpg", 3600)
        first_b = await client.presign_get("b.jpg", 3600)
        second_a = await client.presign_get("a.jpg", 3600)
        first_c = await client.presign_get("c.jpg", 3600)
        second_b = await client.presign_get("b.jpg", 3600)
        return first_a, first_b, second_a, first_c, second_b

    first_a, first_b, second_a, _, second_b = asyncio.run(run())
    assert first_a == second_a
    assert second_b != first_b
    assert [call[1]["Key"] for call in fake_s3.presign_calls] == [
        "a.jpg",
        "b.jpg",
        "c.jpg",
        "b.jpg",
    ]


def test_r2_client_reuses_shared_s3_client_and_closes() -> None:
    client = R2Client(make_settings())
    fake_session = _FakeSession()
    client._session = fake_session  # type: ignore[assignment]

    async def run() -> None:
        await asyncio.gather(
            client.put("a.jpg", b"a", "image/jpeg"),
            client.put("b.jpg", b"b", "image/jpeg"),
        )
        await client.close()
        await client.close()

    asyncio.run(run())
    assert fake_session.client_calls == 1
    assert len(fake_session.contexts) == 1
    assert fake_session.contexts[0].exits == 1
    assert len(fake_session.s3.put_calls) == 2


def test_get_stream_closes_body_without_closing_shared_client() -> None:
    client = R2Client(make_settings())
    fake_session = _FakeSession()
    client._session = fake_session  # type: ignore[assignment]

    async def run() -> tuple[bytes, str]:
        result = await client.get_stream("a.jpg")
        assert result is not None
        chunks, content_type = result
        content = await collect_stream(chunks)
        assert fake_session.s3.body.closed
        assert fake_session.contexts[0].exits == 0
        await client.close()
        return content, content_type

    content, content_type = asyncio.run(run())
    assert content == b"abcdef"
    assert content_type == "image/jpeg"
    assert fake_session.contexts[0].exits == 1
