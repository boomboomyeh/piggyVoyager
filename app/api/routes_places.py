from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_album_service, get_current_session, get_photo_service
from app.service.album_service import AlbumService
from app.service.photo_service import PhotoService

router = APIRouter(prefix="/api/places", dependencies=[Depends(get_current_session)])


@router.get("")
async def list_places(
    album: Annotated[AlbumService, Depends(get_album_service)],
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    places = album.list_places()
    return {"data": {"places": await photos.present_place_summaries(places)}}
