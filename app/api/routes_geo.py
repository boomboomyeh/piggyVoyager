from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, StringConstraints

from app.api.deps import get_current_session, get_geo_service
from app.domain.geo import GeoPoint
from app.service.geo_service import GeoService

router = APIRouter(prefix="/api/geo", dependencies=[Depends(get_current_session)])


class GeoSearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


@router.post("/search")
async def search_geo(
    body: GeoSearchRequest,
    geo: Annotated[GeoService, Depends(get_geo_service)],
) -> dict:
    candidates = await geo.search(body.query)
    return {
        "data": {
            "candidates": [candidate.model_dump(mode="json") for candidate in candidates],
        }
    }


@router.post("/reverse")
async def reverse_geo(
    body: GeoPoint,
    geo: Annotated[GeoService, Depends(get_geo_service)],
) -> dict:
    location = await geo.reverse(body)
    return {"data": {"location": location}}
