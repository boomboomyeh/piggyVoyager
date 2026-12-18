import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.errors import register_error_handlers
from app.api.routes_auth import router as auth_router
from app.api.routes_photo import router as photo_router
from app.config import Settings
from app.domain.album import Album
from app.infrastructure.cookie_auth import CookieAuth
from app.infrastructure.r2_metadata_repository import R2MetadataRepository
from app.infrastructure.r2_photo_storage import R2PhotoStorage
from app.service.album_service import AlbumService
from app.service.auth_service import AuthService
from app.service.photo_service import PhotoService
from tests.helpers import FakeR2Client

AUTH_PASSWORD = "pw"


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    register_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(photo_router)

    r2 = FakeR2Client()
    album = Album()
    lock = asyncio.Lock()
    app.state.settings = Settings(
        r2_account_id="account",
        r2_access_key_id="access",
        r2_secret_access_key="secret",
        r2_bucket_name="bucket",
        auth_password=AUTH_PASSWORD,
        session_secret_key="session-secret",
    )
    app.state.photo_service = PhotoService(
        album, R2PhotoStorage(r2), R2MetadataRepository(r2, "index.json"), lock
    )
    app.state.album_service = AlbumService(album)
    app.state.auth_service = AuthService(CookieAuth(AUTH_PASSWORD, "session-secret", 3600))
    return TestClient(app, raise_server_exceptions=False)
