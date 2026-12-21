from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StringConstraints

from app.api.deps import (
    get_album_service,
    get_current_session,
    get_photo_service,
    get_settings,
)
from app.config import Settings
from app.domain.datetime_types import AwareDatetime
from app.domain.geo import EditableLocationSource, GeoPoint
from app.domain.image_format import (
    ImageFormat,
    ImageTooLargeError,
    UnsupportedImageFormatError,
)
from app.domain.search_query import SearchQuery
from app.service.album_service import AlbumService
from app.service.photo_service import (
    InvalidLocationUpdateError,
    PhotoService,
    PhotoUpdate,
    UploadConfirmationError,
)

router = APIRouter(prefix="/api/photos", dependencies=[Depends(get_current_session)])


@router.get("")
async def list_photos(
    response: Response,
    album: Annotated[AlbumService, Depends(get_album_service)],
    photos: Annotated[PhotoService, Depends(get_photo_service)],
    keyword: str | None = None,
    location: str | None = None,
    location_exact: bool = False,
    unplaced: bool = False,
    start: AwareDatetime | None = None,
    end: AwareDatetime | None = None,
    format: ImageFormat | None = None,
    favorite: bool | None = None,
    hidden: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> dict:
    query = SearchQuery(
        keyword=keyword,
        location=location,
        location_exact=location_exact,
        unplaced=unplaced,
        start=start,
        end=end,
        source_format=format,
        favorite=favorite,
        hidden=hidden,
    )
    matched = album.list_photos(query, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(album.count_photos(query))
    return {"data": await photos.present_photos(matched)}


class LocationUpdateRequest(BaseModel):
    location: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=200)] = None
    geo: GeoPoint | None = None
    source: EditableLocationSource | None = None


class BatchLocationUpdateRequest(LocationUpdateRequest):
    ids: list[UUID] = Field(min_length=1)


class PhotoUpdateRequest(BaseModel):
    location: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=200)] = None
    geo: GeoPoint | None = None
    source: EditableLocationSource | None = None
    caption: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None
    tags: list[str] | None = None
    favorite: bool | None = None
    hidden: bool | None = None


class BatchPhotoUpdateRequest(PhotoUpdateRequest):
    ids: list[UUID] = Field(min_length=1)


class BatchFavoriteRequest(BaseModel):
    ids: list[UUID] = Field(min_length=1)
    favorite: bool


@router.patch("/batch")
async def update_photos_batch(
    body: BatchPhotoUpdateRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    update_fields = body.model_fields_set - {"ids"}
    if not update_fields:
        raise HTTPException(status_code=422, detail="请至少提供一个要修改的字段")
    update = _build_photo_update(body)
    try:
        updated, missing = await photos.update_photos(body.ids, update)
    except InvalidLocationUpdateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "data": {
            "updated": [str(photo.id) for photo in updated],
            "missing": [str(photo_id) for photo_id in missing],
        }
    }


@router.patch("/batch-favorite")
async def update_photos_favorite_batch(
    body: BatchFavoriteRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    updated, missing = await photos.update_favorites(body.ids, favorite=body.favorite)
    return {
        "data": {
            "updated": [str(photo.id) for photo in updated],
            "missing": [str(photo_id) for photo_id in missing],
        }
    }


@router.patch("/batch-location")
async def update_photos_location_batch(
    body: BatchLocationUpdateRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    try:
        updated, missing = await photos.update_locations(
            body.ids,
            location=body.location,
            geo=body.geo,
            source=body.source,
        )
    except InvalidLocationUpdateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "data": {
            "updated": [str(photo.id) for photo in updated],
            "missing": [str(photo_id) for photo_id in missing],
        }
    }


@router.get("/{photo_id}")
async def get_photo(
    photo_id: UUID,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    photo = photos.get(photo_id)
    if photo is None:
        raise HTTPException(status_code=404, detail="照片不存在")
    return {"data": await photos.present_photo(photo)}


@router.patch("/{photo_id}")
async def update_photo(
    photo_id: UUID,
    body: PhotoUpdateRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    update = _build_photo_update(body)
    try:
        updated = await photos.update_photo(photo_id, update)
    except InvalidLocationUpdateError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="照片不存在")
    return {"data": await photos.present_photo(updated)}


@router.get("/{photo_id}/content")
async def get_photo_content(
    photo_id: UUID,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
    variant: Literal["original", "thumb", "webp", "jpeg"] = "original",
) -> StreamingResponse:
    result = await photos.get_content(photo_id, variant)
    if result is None:
        raise HTTPException(status_code=404, detail="照片或对应版本不存在")
    chunks, content_type = result
    return StreamingResponse(chunks, media_type=content_type)


@router.post("", status_code=201)
async def upload_photo(
    file: Annotated[UploadFile, File()],
    photos: Annotated[PhotoService, Depends(get_photo_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    location: Annotated[str | None, Form()] = None,
    tags: Annotated[str | None, Form()] = None,
    caption: Annotated[str, Form()] = "",
) -> dict:
    content = await file.read(settings.max_upload_bytes + 1)
    filename = file.filename or "photo"
    tag_list = _split_tags(tags)
    try:
        photo = await photos.upload(
            content=content,
            filename=filename,
            location=location,
            tags=tag_list,
            caption=caption,
        )
    except ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except UnsupportedImageFormatError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"data": photo.model_dump(mode="json")}


@router.post("/batch", status_code=201)
async def upload_photos_batch(
    files: Annotated[list[UploadFile], File()],
    photos: Annotated[PhotoService, Depends(get_photo_service)],
    settings: Annotated[Settings, Depends(get_settings)],
    location: Annotated[str | None, Form()] = None,
    tags: Annotated[str | None, Form()] = None,
    caption: Annotated[str, Form()] = "",
) -> dict:
    if not files:
        raise HTTPException(status_code=422, detail="请至少选择一个文件")

    tag_list = _split_tags(tags)
    uploaded: list[dict] = []
    errors: list[dict] = []
    for file in files:
        filename = file.filename or "photo"
        content = await file.read(settings.max_upload_bytes + 1)
        try:
            photo = await photos.upload(
                content=content,
                filename=filename,
                location=location,
                tags=tag_list,
                caption=caption,
            )
        except ImageTooLargeError as exc:
            errors.append({"filename": filename, "code": "payload_too_large", "message": str(exc)})
        except UnsupportedImageFormatError as exc:
            errors.append({"filename": filename, "code": "validation_error", "message": str(exc)})
        else:
            uploaded.append(photo.model_dump(mode="json"))
    return {"data": {"photos": uploaded, "errors": errors}}


class BatchDeleteRequest(BaseModel):
    ids: list[UUID]


DownloadFormat = Literal["original", "webp", "jpeg"]


class DownloadRequest(BaseModel):
    ids: list[UUID]
    format: DownloadFormat = "original"


class DownloadLinksRequest(BaseModel):
    ids: list[UUID]
    formats: list[DownloadFormat] = ["original"]


class PresignFileRequest(BaseModel):
    index: int
    filename: str
    size: int


class PresignRequest(BaseModel):
    files: list[PresignFileRequest]


class ConfirmItem(BaseModel):
    photo_id: UUID
    key: str
    filename: str


class ConfirmRequest(BaseModel):
    items: list[ConfirmItem]
    location: str | None = None
    tags: str | None = None
    caption: str = ""


@router.post("/presign")
async def presign_uploads(
    body: PresignRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    if not body.files:
        raise HTTPException(status_code=422, detail="请至少选择一个文件")
    uploads, errors = await photos.presign_uploads(
        [(item.index, item.filename, item.size) for item in body.files]
    )
    return {
        "data": {
            "items": [
                {
                    "index": upload.index,
                    "filename": upload.filename,
                    "photo_id": str(upload.photo_id),
                    "key": upload.key,
                    "upload_url": upload.upload_url,
                    "headers": upload.headers,
                    "expires_in": upload.expires_in,
                }
                for upload in uploads
            ],
            "errors": [
                {
                    "index": error.index,
                    "filename": error.filename,
                    "code": error.code,
                    "message": error.message,
                }
                for error in errors
            ],
        }
    }


@router.post("/confirm", status_code=201)
async def confirm_uploads(
    body: ConfirmRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    if not body.items:
        raise HTTPException(status_code=422, detail="请至少确认一个文件")
    tag_list = _split_tags(body.tags)
    uploaded: list[dict] = []
    errors: list[dict] = []
    for item in body.items:
        try:
            photo = await photos.confirm_upload(
                item.photo_id,
                item.key,
                item.filename,
                location=body.location,
                tags=tag_list,
                caption=body.caption,
            )
        except ImageTooLargeError as exc:
            errors.append(
                {
                    "photo_id": str(item.photo_id),
                    "filename": item.filename,
                    "code": "payload_too_large",
                    "message": str(exc),
                }
            )
        except UploadConfirmationError as exc:
            errors.append(
                {
                    "photo_id": str(item.photo_id),
                    "filename": item.filename,
                    "code": "validation_error",
                    "message": str(exc),
                }
            )
        else:
            uploaded.append(photo.model_dump(mode="json"))
    return {"data": {"photos": uploaded, "errors": errors}}


@router.post("/download")
async def download_photos(
    body: DownloadRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> StreamingResponse:
    entries = photos.plan_archive(body.ids, body.format)
    if not entries:
        raise HTTPException(status_code=404, detail="没有可下载的照片")
    return StreamingResponse(
        photos.stream_archive(entries),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="piggyvoyager-photos.zip"'},
    )


@router.post("/download-links")
async def download_photo_links(
    body: DownloadLinksRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    links = await photos.create_download_links(body.ids, body.formats or ["original"])
    if not links:
        raise HTTPException(status_code=404, detail="没有可下载的照片")
    return {"data": {"files": [{"filename": link.filename, "url": link.url} for link in links]}}


@router.delete("/{photo_id}")
async def delete_photo(
    photo_id: UUID,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    deleted, _ = await photos.delete_photos([photo_id])
    if not deleted:
        raise HTTPException(status_code=404, detail="照片不存在")
    return {"data": {"deleted": True}}


@router.post("/batch-delete")
async def delete_photos_batch(
    body: BatchDeleteRequest,
    photos: Annotated[PhotoService, Depends(get_photo_service)],
) -> dict:
    deleted, missing = await photos.delete_photos(body.ids)
    return {
        "data": {
            "deleted": [str(photo_id) for photo_id in deleted],
            "missing": [str(photo_id) for photo_id in missing],
        }
    }


def _build_photo_update(body: PhotoUpdateRequest) -> PhotoUpdate:
    fields = body.model_fields_set
    return PhotoUpdate(
        caption=(body.caption or "") if "caption" in fields else None,
        tags=(body.tags or []) if "tags" in fields else None,
        favorite=body.favorite if "favorite" in fields else None,
        hidden=body.hidden if "hidden" in fields else None,
        location_set=bool({"location", "geo", "source"} & fields),
        location=body.location,
        geo=body.geo,
        source=body.source,
    )


def _split_tags(tags: str | None) -> list[str]:
    if not tags:
        return []
    return [tag.strip() for tag in tags.split(",") if tag.strip()]
