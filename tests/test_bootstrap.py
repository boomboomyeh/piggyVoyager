import asyncio
from types import SimpleNamespace

import pytest

import app.bootstrap as bootstrap_module
from app.config import Settings
from app.domain.album import Album
from app.service.album_service import AlbumService
from app.service.auth_service import AuthService
from app.service.conversion_service import ConversionService
from app.service.geo_service import GeoService
from app.service.photo_service import PhotoService
from tests.helpers import make_settings


class _FakeRepository:
    def __init__(self, *_args: object) -> None:
        pass

    async def load(self) -> Album:
        return Album()


def _settings() -> Settings:
    return make_settings()


def test_bootstrap_injects_settings_and_services(monkeypatch: pytest.MonkeyPatch) -> None:
    r2_client = object()
    monkeypatch.setattr(bootstrap_module, "R2Client", lambda _settings: r2_client)
    monkeypatch.setattr(bootstrap_module, "R2PhotoStorage", lambda _client: object())
    monkeypatch.setattr(bootstrap_module, "R2MetadataRepository", _FakeRepository)
    monkeypatch.setattr(
        bootstrap_module,
        "CookieAuth",
        lambda _pw, _key, _max_age, _pending_max_age: object(),
    )
    monkeypatch.setattr(bootstrap_module, "PillowImageConverter", lambda _settings: object())
    monkeypatch.setattr(bootstrap_module, "PillowExifExtractor", lambda: object())
    monkeypatch.setattr(bootstrap_module, "GoogleGeocoder", lambda _key, _timeout: object())

    settings = _settings()
    state = SimpleNamespace()
    asyncio.run(bootstrap_module.bootstrap(settings, state))

    assert state.settings is settings
    assert state.r2_client is r2_client
    assert isinstance(state.photo_service, PhotoService)
    assert isinstance(state.album_service, AlbumService)
    assert isinstance(state.auth_service, AuthService)
    assert isinstance(state.geo_service, GeoService)
    assert isinstance(state.conversion_service, ConversionService)
