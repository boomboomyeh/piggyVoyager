from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.api.deps import (
    get_album_service,
    get_current_session,
    get_photo_service,
    get_settings,
)
from app.config import Settings
from app.domain.datetime_types import AwareDatetime
from app.domain.image_format import ImageTooLargeError, UnsupportedImageFormatError
from app.domain.search_query import SearchQuery
from app.service.album_service import AlbumService
from app.service.photo_service import PhotoService

router = APIRouter(prefix="/api/photos", dependencies=[Depends(get_current_session)])


@router.get("")
async def list_photos(
    album: Annotated[AlbumService, Depends(get_album_service)],
    keyword: str | None = None,
    location: str | None = None,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict:
    query = SearchQuery(keyword=keyword, location=location, start=start, end=end)
    photos = album.list_photos(query, limit=limit, offset=offset)
    return {"data": [photo.model_dump(mode="json") for photo in photos]}


@router.get("/{photo_id}")
async def get_photo(
    photo_id: UUID,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    photo = photos.get(photo_id)
    if photo is None:
        raise HTTPException(status_code=404, detail="照片不存在")
    return {"data": photo.model_dump(mode="json")}


@router.get("/{photo_id}/content")
async def get_photo_content(
    photo_id: UUID,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
    variant: Literal["original", "webp", "jpeg"] = "original",
) -> StreamingResponse:
    result = await photos.get_content(photo_id, variant)
    if result is None:
        raise HTTPException(status_code=404, detail="照片不存在")
    chunks, content_type = result
    return StreamingResponse(chunks, media_type=content_type)


@router.post("", status_code=201)
async def upload_photo(
    file: Annotated[UploadFile, File()],
    photos: Annotated[PhotoService, Depends(get_photo_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    taken_at: Annotated[AwareDatetime | None, Form()] = None,
    location: Annotated[str | None, Form()] = None,
    tags: Annotated[str | None, Form()] = None,
    caption: Annotated[str, Form()] = "",
) -> dict:
    content = await file.read(settings.max_upload_bytes + 1)
    filename = file.filename or "photo"
    tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()] if tags else []
    try:
        photo = await photos.upload(
            content=content,
            filename=filename,
            taken_at=taken_at,
            location=location,
            tags=tag_list,
            caption=caption,
        )
    except ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except UnsupportedImageFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"data": photo.model_dump(mode="json")}
