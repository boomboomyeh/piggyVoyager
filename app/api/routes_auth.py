from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel

from app.api.deps import (
    COOKIE_NAME,
    get_auth_service,
    get_current_session,
    get_login_rate_limiter,
    get_settings,
)
from app.config import Settings
from app.service.auth_service import AuthService
from app.service.login_rate_limiter import LoginRateLimiter

router = APIRouter(prefix="/api")


class LoginRequest(BaseModel):
    password: str


@router.post("/login")
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    limiter: Annotated[LoginRateLimiter, Depends(get_login_rate_limiter)],
) -> dict:
    client_key = _client_key(request)
    retry_after = limiter.retry_after(client_key)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail="尝试次数过多，请稍后再试",
            headers={"Retry-After": str(retry_after)},
        )
    token = auth.login(body.password)
    if token is None:
        limiter.record_failure(client_key)
        raise HTTPException(status_code=401, detail="口令错误")
    limiter.reset(client_key)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return {"data": {"authenticated": True}}


@router.post("/logout")
async def logout(response: Response) -> dict:
    response.delete_cookie(COOKIE_NAME)
    return {"data": {"authenticated": False}}


@router.get("/session", dependencies=[Depends(get_current_session)])
async def session() -> dict:
    return {"data": {"authenticated": True}}


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("cf-connecting-ip")
    if forwarded:
        return forwarded
    return request.client.host if request.client else "unknown"
