import asyncio
import uuid

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile

from .. import config
from ..db import db
from ..deps import client_ip, get_active_user
from ..errors import invalid_request, not_found
from ..models import AvatarUpdateRequest, User, new_id, utcnow_iso
from ..services import avatar_service, storage_service

router = APIRouter(tags=["avatar"])


@router.get("/avatar/presets")
async def presets():
    return {"presets": config.PRESET_AVATARS}


@router.get("/avatar")
async def my_avatar(user: User = Depends(get_active_user)):
    avatar = await avatar_service.ensure_avatar(user.id)
    return {"image_url": avatar.image_url, "source": avatar.source, "preset_id": avatar.preset_id}


@router.put("/avatar")
async def update_avatar(payload: AvatarUpdateRequest, request: Request,
                        user: User = Depends(get_active_user)):
    if payload.media_path:
        owned = await db.media.find_one({"storage_path": payload.media_path, "user_id": user.id})
        if not owned:
            raise invalid_request("Unknown avatar image.")
    avatar = await avatar_service.set_avatar(
        user.id, preset_id=payload.preset_id, media_path=payload.media_path,
        ip=client_ip(request),
    )
    return {"image_url": avatar.image_url, "source": avatar.source, "preset_id": avatar.preset_id}


@router.post("/avatar/upload")
async def upload_avatar(request: Request, file: UploadFile = File(...),
                        user: User = Depends(get_active_user)):
    if not storage_service.is_configured():
        from ..errors import ApiError
        raise ApiError(503, "STORAGE_UNAVAILABLE",
                       "Photo uploads aren't available yet. You can keep using an avatar for now.")
    data = await file.read()
    if not data:
        raise invalid_request("The uploaded file is empty.")
    if len(data) > config.MAX_AVATAR_BYTES:
        raise invalid_request("Images must be 2 MB or smaller.")

    # Never trust client-declared metadata: sniff the real image signature.
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        content_type, ext = "image/png", "png"
    elif data[:3] == b"\xff\xd8\xff":
        content_type, ext = "image/jpeg", "jpg"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        content_type, ext = "image/webp", "webp"
    else:
        raise invalid_request("Only PNG, JPEG or WebP images are supported.")

    path = f"{config.APP_STORAGE_PREFIX}/avatars/{user.id}/{uuid.uuid4()}.{ext}"
    result = await asyncio.to_thread(storage_service.put_object, path, data, content_type)
    stored_path = result["path"].lstrip("/")

    await db.media.insert_one({
        "_id": new_id(),
        "user_id": user.id,
        "storage_path": stored_path,
        "content_type": content_type,
        "size": result.get("size", len(data)),
        "kind": "AVATAR",
        "is_deleted": False,
        "created_at": utcnow_iso(),
    })
    return {"media_path": stored_path, "url": f"/api/media/{stored_path}"}


@router.get("/media/{path:path}")
async def media(path: str):
    record = await db.media.find_one({"storage_path": path, "is_deleted": False})
    if not record:
        raise not_found("MEDIA_NOT_FOUND", "Image not found.")
    data, content_type = await asyncio.to_thread(storage_service.get_object, path)
    return Response(
        content=data,
        media_type=record.get("content_type", content_type),
        headers={"Cache-Control": "public, max-age=86400"},
    )
