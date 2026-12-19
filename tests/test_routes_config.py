import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from tests.helpers import make_settings


@pytest.fixture
def app_settings() -> Settings:
    return make_settings(google_maps_api_key="browser-key")


def _login(client: TestClient) -> None:
    client.post("/api/login", json={"password": "pw"})


def test_config_requires_auth(client: TestClient) -> None:
    assert client.get("/api/config").status_code == 401


def test_config_returns_maps_key(client: TestClient) -> None:
    _login(client)
    resp = client.get("/api/config")
    assert resp.status_code == 200
    assert resp.json() == {"data": {"google_maps_api_key": "browser-key"}}
