from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from app.api.deps import COOKIE_NAME, get_auth_service, get_current_session, get_settings
from app.config import Settings
from app.service.auth_service import AuthService

router = APIRouter(prefix="/api")


class LoginRequest(BaseModel):
    password: str


@router.post("/login")
async def login(
    body: LoginRequest,
    response: Response,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict:
    token = auth.login(body.password)
    if token is None:
        raise HTTPException(status_code=401, detail="口令错误")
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
