import asyncio
from types import SimpleNamespace

import pytest

import app.service as service_pkg
from app.config import Settings
from app.domain.album import Album
from app.service.album_service import AlbumService
from app.service.auth_service import AuthService
from app.service.photo_service import PhotoService


class _FakeRepository:
    def __init__(self, *_args: object) -> None:
        pass

    async def load(self) -> Album:
        return Album()


def _settings() -> Settings:
    return Settings(
        r2_account_id="account",
        r2_access_key_id="access",
        r2_secret_access_key="secret",
        r2_bucket_name="bucket",
        auth_password="pw",
        session_secret_key="session-secret",
    )


def test_bootstrap_injects_settings_and_services(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service_pkg, "R2Client", lambda _settings: object())
    monkeypatch.setattr(service_pkg, "R2PhotoStorage", lambda _client: object())
    monkeypatch.setattr(service_pkg, "R2MetadataRepository", _FakeRepository)
    monkeypatch.setattr(service_pkg, "CookieAuth", lambda _pw, _key: object())

    settings = _settings()
    state = SimpleNamespace()
    asyncio.run(service_pkg.bootstrap(settings, state))

    assert state.settings is settings
    assert isinstance(state.photo_service, PhotoService)
    assert isinstance(state.album_service, AlbumService)
    assert isinstance(state.auth_service, AuthService)
