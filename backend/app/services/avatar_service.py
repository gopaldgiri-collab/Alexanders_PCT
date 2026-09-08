from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import invalid_request
from ..models import Avatar, utcnow_iso
from . import audit_service


def preset_url(preset_id: str) -> str:
    for preset in config.PRESET_AVATARS:
        if preset["id"] == preset_id:
            return preset["url"]
    raise invalid_request("Unknown avatar preset.")


async def get_avatar(user_id: str) -> Avatar | None:
    return Avatar.from_mongo(await db.avatars.find_one({"user_id": user_id}))


async def ensure_avatar(user_id: str) -> Avatar:
    avatar = await get_avatar(user_id)
    if avatar:
        return avatar
    default = config.PRESET_AVATARS[0]
    avatar = Avatar(
        user_id=user_id, source="PRESET", preset_id=default["id"], image_url=default["url"]
    )
    try:
        await db.avatars.insert_one(avatar.to_mongo())
    except DuplicateKeyError:
        avatar = await get_avatar(user_id)
    return avatar


async def set_avatar(user_id: str, *, preset_id=None, media_path=None, metadata=None, ip=None) -> Avatar:
    if preset_id:
        update = {"source": "PRESET", "preset_id": preset_id, "image_url": preset_url(preset_id)}
    elif media_path:
        update = {"source": "UPLOAD", "preset_id": None, "image_url": f"/api/media/{media_path}"}
    else:
        raise invalid_request("Select a preset avatar or upload an image.")

    update["metadata"] = metadata or {}
    update["updated_at"] = utcnow_iso()

    await ensure_avatar(user_id)
    await db.avatars.update_one({"user_id": user_id}, {"$set": update})
    await audit_service.record(
        audit_service.AVATAR_UPDATED, actor_user_id=user_id,
        metadata={"source": update["source"]}, ip=ip,
    )
    return await get_avatar(user_id)
