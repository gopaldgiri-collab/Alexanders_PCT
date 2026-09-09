"""Unified notification system for the Alexander digital society.

Notifications are always created server-side. A logical event can only produce
one notification: `event_key` carries a unique partial index.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import notification_not_found
from ..models import Notification, new_id, utcnow_iso

logger = logging.getLogger("alexander.notifications")


async def create(*, recipient_user_id: str, notification_type: str,
                 actor_user_id: str | None = None, target_type: str | None = None,
                 target_id: str | None = None, message: str | None = None,
                 event_key: str | None = None, metadata: dict | None = None,
                 refresh: bool = False) -> Notification | None:
    """Create a notification, ignoring duplicates for the same logical event.

    `refresh=True` re-surfaces an existing notification (used for messaging, so a
    conversation produces one live notification instead of one per message).
    """
    if not recipient_user_id or recipient_user_id == actor_user_id:
        return None

    now = utcnow_iso()
    if event_key and refresh:
        await db.notifications.update_one(
            {"event_key": event_key},
            {
                "$setOnInsert": {"_id": new_id(), "recipient_user_id": recipient_user_id,
                                 "notification_type": notification_type,
                                 "event_key": event_key},
                "$set": {"actor_user_id": actor_user_id, "target_type": target_type,
                         "target_id": target_id, "message": message,
                         "metadata": metadata or {}, "read": False, "read_at": None,
                         "created_at": now, "updated_at": now},
            },
            upsert=True,
        )
        doc = await db.notifications.find_one({"event_key": event_key})
        return Notification.from_mongo(doc)

    notification = Notification(
        recipient_user_id=recipient_user_id,
        notification_type=notification_type,
        actor_user_id=actor_user_id,
        target_type=target_type,
        target_id=target_id,
        message=message,
        event_key=event_key,
        metadata=metadata or {},
    )
    try:
        await db.notifications.insert_one(notification.to_mongo())
    except DuplicateKeyError:
        return None
    return notification


async def _actor_view(actor_user_id: str | None) -> dict | None:
    if not actor_user_id:
        return None
    identity = await db.alexander_identities.find_one(
        {"user_id": actor_user_id}, {"alexander_id": 1}
    )
    if not identity:
        return None
    avatar = await db.avatars.find_one({"user_id": actor_user_id}, {"image_url": 1})
    profile = await db.citizen_profiles.find_one({"user_id": actor_user_id}, {"digital_title": 1})
    return {
        "alexander_id": identity["alexander_id"],
        "avatar_url": avatar.get("image_url") if avatar else None,
        "digital_title": profile.get("digital_title") if profile else None,
    }


async def view(doc: dict) -> dict:
    return {
        "notification_id": doc["_id"],
        "notification_type": doc.get("notification_type"),
        "message": doc.get("message"),
        "target_type": doc.get("target_type"),
        "target_id": doc.get("target_id"),
        "read": bool(doc.get("read")),
        "created_at": doc.get("created_at"),
        "actor": await _actor_view(doc.get("actor_user_id")),
        "metadata": doc.get("metadata") or {},
    }


async def list_for(user_id: str, *, page: int = 1, page_size: int = config.NOTIFICATION_PAGE_SIZE,
                   unread_only: bool = False) -> dict:
    page_size = max(1, min(page_size, config.NOTIFICATION_PAGE_MAX_SIZE))
    page = max(1, page)
    query: dict = {"recipient_user_id": user_id}
    if unread_only:
        query["read"] = False
    total = await db.notifications.count_documents(query)
    docs = await db.notifications.find(query).sort("created_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    return {
        "items": [await view(d) for d in docs],
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": (page - 1) * page_size + len(docs) < total,
        "unread": await unread_count(user_id),
    }


async def unread_count(user_id: str) -> int:
    return await db.notifications.count_documents({"recipient_user_id": user_id, "read": False})


async def mark_read(user_id: str, notification_id: str) -> dict:
    now = utcnow_iso()
    result = await db.notifications.update_one(
        {"_id": notification_id, "recipient_user_id": user_id},
        {"$set": {"read": True, "read_at": now, "updated_at": now}},
    )
    if result.matched_count == 0:
        raise notification_not_found()
    return {"notification_id": notification_id, "read": True,
            "unread": await unread_count(user_id)}


async def mark_all_read(user_id: str) -> dict:
    now = utcnow_iso()
    result = await db.notifications.update_many(
        {"recipient_user_id": user_id, "read": False},
        {"$set": {"read": True, "read_at": now, "updated_at": now}},
    )
    return {"marked_read": result.modified_count, "unread": 0}


async def remove_between(user_a: str, user_b: str):
    """Used when a citizen is blocked: pending social prompts stop appearing."""
    await db.notifications.delete_many({
        "$or": [
            {"recipient_user_id": user_a, "actor_user_id": user_b},
            {"recipient_user_id": user_b, "actor_user_id": user_a},
        ],
        "notification_type": {"$in": ["CONNECTION_REQUEST", "NEW_MESSAGE", "NEW_FOLLOWER"]},
    })
