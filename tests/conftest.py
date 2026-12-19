import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.errors import register_error_handlers
from app.api.routes_auth import router as auth_router
from app.api.routes_config import router as config_router
from app.api.routes_geo import router as geo_router
from app.api.routes_photo import router as photo_router
from app.config import Settings
from app.domain.album import Album
from app.infrastructure.cookie_auth import CookieAuth
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.album_service import AlbumService
from app.service.auth_service import AuthService
from app.service.geo_service import GeoService
from app.service.photo_service import PhotoService
from tests.helpers import FakeGeocoder, FakeR2Client, make_settings

AUTH_PASSWORD = "pw"


@pytest.fixture
def app_settings() -> Settings:
    return make_settings()


@pytest.fixture
def client(app_settings: Settings) -> TestClient:
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(config_router)
    app.include_router(geo_router)
    app.include_router(photo_router)

    r2 = FakeR2Client()
    album = Album()
    lock = asyncio.Lock()
    settings = app_settings
    app.state.settings = settings
    app.state.photo_service = PhotoService(
        album,
        R2PhotoStorage(r2),
        R2MetadataRepository(r2, "index.json"),
        lock,
        settings,
    )
    app.state.album_service = AlbumService(album)
    app.state.auth_service = AuthService(CookieAuth(AUTH_PASSWORD, "session-secret", 3600))
    app.state.geo_service = GeoService(FakeGeocoder())
    return TestClient(app, raise_server_exceptions=False)
