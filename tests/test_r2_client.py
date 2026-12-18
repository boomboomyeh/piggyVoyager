import asyncio

from app.infrastructure.r2_client import R2Client
from tests.helpers import make_settings


def test_presign_get_builds_path_style_signed_url() -> None:
    client = R2Client(make_settings())
    url = asyncio.run(client.presign_get("photos/2024/08/a.jpg", 120))
    assert url.startswith("https://account.r2.cloudflarestorage.com/bucket/photos/2024/08/a.jpg?")
    assert "X-Amz-Expires=120" in url
    assert "X-Amz-Signature=" in url


def test_presign_put_signs_content_type() -> None:
    client = R2Client(make_settings())
    url = asyncio.run(client.presign_put("photos/2024/08/b.jpg", "image/jpeg", 60))
    assert url.startswith("https://account.r2.cloudflarestorage.com/bucket/photos/2024/08/b.jpg?")
    assert "X-Amz-Expires=60" in url
    assert "content-type%3Bhost" in url
