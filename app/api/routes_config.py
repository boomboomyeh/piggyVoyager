from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_current_session, get_settings
from app.config import Settings

router = APIRouter(prefix="/api", dependencies=[Depends(get_current_session)])


@router.get("/config")
async def get_config(settings: Annotated[Settings, Depends(get_settings)]) -> dict:
    """Return browser-visible runtime configuration for the frontend."""
    return {"data": {"google_maps_api_key": settings.google_maps_api_key}}
