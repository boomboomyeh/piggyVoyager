from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, StringConstraints

from app.api.deps import (
    COOKIE_NAME,
    PENDING_COOKIE_NAME,
    get_auth_service,
    get_current_session,
    get_login_rate_limiter,
    get_settings,
)
from app.config import Settings
from app.service.auth_service import (
    AuthService,
    PendingChallengeError,
    TotpVerificationError,
)
from app.service.login_rate_limiter import LoginRateLimiter

router = APIRouter(prefix="/api")


class LoginRequest(BaseModel):
    password: str


class TotpLoginRequest(BaseModel):
    code: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=6, max_length=6, pattern=r"^\d{6}$"),
    ]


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
    _raise_if_rate_limited(limiter, client_key)
    result = auth.login(body.password)
    if result is None:
        limiter.record_failure(client_key)
        raise HTTPException(status_code=401, detail="口令错误")
    limiter.reset(client_key)
    if result.requires_totp and result.pending_token is not None:
        response.set_cookie(
            key=PENDING_COOKIE_NAME,
            value=result.pending_token,
            max_age=settings.totp_pending_max_age_seconds,
            httponly=True,
            samesite="lax",
            secure=settings.cookie_secure,
        )
        return {"data": {"requires_totp": True, "authenticated": False}}
    if result.session_token is None:
        raise HTTPException(status_code=401, detail="口令错误")
    response.delete_cookie(PENDING_COOKIE_NAME)
    _set_session_cookie(response, result.session_token, settings)
    return {"data": {"authenticated": True}}


@router.post("/login/totp")
async def login_totp(
    body: TotpLoginRequest,
    request: Request,
    response: Response,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    limiter: Annotated[LoginRateLimiter, Depends(get_login_rate_limiter)],
) -> dict:
    client_key = _client_key(request)
    _raise_if_rate_limited(limiter, client_key)
    pending_token = request.cookies.get(PENDING_COOKIE_NAME)
    if not pending_token:
        raise HTTPException(status_code=401, detail="验证已过期，请重新登录")
    try:
        session_token = auth.complete_totp_login(pending_token, body.code)
    except PendingChallengeError as exc:
        response.delete_cookie(PENDING_COOKIE_NAME)
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except TotpVerificationError as exc:
        limiter.record_failure(client_key)
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    limiter.reset(client_key)
    response.delete_cookie(PENDING_COOKIE_NAME)
    _set_session_cookie(response, session_token, settings)
    return {"data": {"authenticated": True}}


@router.post("/logout")
async def logout(response: Response) -> dict:
    response.delete_cookie(COOKIE_NAME)
    response.delete_cookie(PENDING_COOKIE_NAME)
    return {"data": {"authenticated": False}}


@router.get("/session", dependencies=[Depends(get_current_session)])
async def session() -> dict:
    return {"data": {"authenticated": True}}


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )


def _raise_if_rate_limited(limiter: LoginRateLimiter, client_key: str) -> None:
    retry_after = limiter.retry_after(client_key)
    if retry_after:
        raise HTTPException(
            status_code=429,
            detail="尝试次数过多，请稍后再试",
            headers={"Retry-After": str(retry_after)},
        )


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("cf-connecting-ip")
    if forwarded:
        return forwarded
    return request.client.host if request.client else "unknown"
