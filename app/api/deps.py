from typing import Annotated

from fastapi import Depends, HTTPException, Request

from app.config import Settings
from app.service.album_service import AlbumService
from app.service.auth_service import AuthService
from app.service.geo_service import GeoService
from app.service.login_rate_limiter import LoginRateLimiter
from app.service.photo_service import PhotoService

COOKIE_NAME = "piggyvoyager_session"
PENDING_COOKIE_NAME = "piggyvoyager_2fa"


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_album_service(request: Request) -> AlbumService:
    return request.app.state.album_service


def get_photo_service(request: Request) -> PhotoService:
    return request.app.state.photo_service


def get_geo_service(request: Request) -> GeoService:
    return request.app.state.geo_service


def get_login_rate_limiter(request: Request) -> LoginRateLimiter:
    return request.app.state.login_rate_limiter


def get_current_session(
    request: Request,
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> None:
    """Reject requests without a valid signed session cookie."""
    token = request.cookies.get(COOKIE_NAME)
    if token is None or not auth.verify_token(token):
        raise HTTPException(status_code=401, detail="未登录或会话已过期")
