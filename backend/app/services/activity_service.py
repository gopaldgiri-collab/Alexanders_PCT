"""Lightweight social activity foundation.

This is deliberately NOT a full social feed: no likes, reactions, comments,
shares, hashtags or recommendations. Activities are filtered server-side —
private activity never leaves the backend.
"""
import logging

from .. import config
from ..db import db
from ..models import ActivityEvent, ActivityType, ActivityVisibility, utcnow_iso

logger = logging.getLogger("alexander.activity")


async def record(actor_user_id: str, event_type: str, *, target_type: str | None = None,
                 target_id: str | None = None, message: str | None = None,
                 visibility: str = ActivityVisibility.PUBLIC.value,
                 metadata: dict | None = None, once: bool = False) -> ActivityEvent | None:
    """Record a world/social activity. Never raises into the calling workflow."""
    try:
        if once:
            query = {"actor_user_id": actor_user_id, "event_type": event_type}
            if target_id:
                query["target_id"] = target_id
            if await db.activity_events.find_one(query, {"_id": 1}):
                return None
        event = ActivityEvent(
            actor_user_id=actor_user_id,
            event_type=event_type,
            target_type=target_type,
            target_id=target_id,
            visibility=visibility,
            message=message,
            metadata=metadata or {},
        )
        await db.activity_events.insert_one(event.to_mongo())
        return event
    except Exception as exc:  # social activity must never break Phase 1-4 flows
        logger.warning("Activity record failed (%s): %s", event_type, exc)
        return None


async def ensure_join_event(user_id: str):
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"created_at": 1})
    await record(
        user_id, ActivityType.CITIZEN_JOINED.value,
        message="Became an Alexander citizen",
        metadata={"joined_at": (identity or {}).get("created_at")},
        once=True,
    )


async def _actor_view(user_id: str) -> dict | None:
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    if not identity:
        return None
    avatar = await db.avatars.find_one({"user_id": user_id}, {"image_url": 1})
    profile = await db.citizen_profiles.find_one({"user_id": user_id}, {"digital_title": 1})
    return {
        "alexander_id": identity["alexander_id"],
        "avatar_url": avatar.get("image_url") if avatar else None,
        "digital_title": (profile or {}).get("digital_title"),
    }


async def feed(viewer_user_id: str, *, scope: str = "FOLLOWING", page: int = 1,
               page_size: int = config.ACTIVITY_PAGE_SIZE,
               actor_user_id: str | None = None) -> dict:
    """Chronological, paginated and privacy-filtered at the database level."""
    from . import citizen_service, social_service

    page_size = max(1, min(page_size, config.ACTIVITY_PAGE_MAX_SIZE))
    page = max(1, page)

    blocked = await social_service.blocked_user_ids(viewer_user_id)
    query: dict = {}

    if actor_user_id:
        if actor_user_id in blocked:
            return {"items": [], "page": page, "page_size": page_size, "total": 0,
                    "has_more": False}
        query["actor_user_id"] = actor_user_id
    elif scope == "ME":
        query["actor_user_id"] = viewer_user_id
    elif scope == "WORLD":
        query["actor_user_id"] = {"$nin": list(blocked)} if blocked else {"$exists": True}
    else:  # FOLLOWING — the citizen's own journey plus citizens they follow
        following = await social_service.following_ids(viewer_user_id)
        actors = [uid for uid in following if uid not in blocked] + [viewer_user_id]
        query["actor_user_id"] = {"$in": actors}

    if scope != "ME" and not actor_user_id:
        query["visibility"] = {"$in": [ActivityVisibility.PUBLIC.value,
                                       ActivityVisibility.CONNECTIONS.value]}

    # Over-fetch a bounded window, then apply per-actor privacy.
    scan = await db.activity_events.find(query).sort("created_at", -1) \
        .limit(page * page_size + page_size * 4).to_list(page * page_size + page_size * 4)

    visible: list[dict] = []
    allowed_cache: dict[str, bool] = {}
    for doc in scan:
        actor = doc["actor_user_id"]
        if actor == viewer_user_id:
            visible.append(doc)
            continue
        if actor not in allowed_cache:
            settings = await citizen_service.read_settings(actor)
            shows = bool(settings.show_activity) and \
                citizen_service.effective_visibility(settings) != "PRIVATE"
            allowed_cache[actor] = shows
        if not allowed_cache[actor]:
            continue
        if doc.get("visibility") == ActivityVisibility.CONNECTIONS.value and \
                not await social_service.are_connected(viewer_user_id, actor):
            continue
        visible.append(doc)

    start = (page - 1) * page_size
    window = visible[start:start + page_size]
    return {
        "items": [
            {
                "activity_id": d["_id"],
                "event_type": d.get("event_type"),
                "message": d.get("message"),
                "target_type": d.get("target_type"),
                "target_id": d.get("target_id"),
                "metadata": d.get("metadata") or {},
                "created_at": d.get("created_at"),
                "actor": await _actor_view(d["actor_user_id"]),
            }
            for d in window
        ],
        "page": page,
        "page_size": page_size,
        "total": len(visible),
        "has_more": start + page_size < len(visible),
        "scope": scope,
    }


_ = utcnow_iso  # timestamps come from the model defaults
