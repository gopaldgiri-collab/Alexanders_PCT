"""Phase 5 — digital society API.

Every endpoint derives the acting citizen from the authenticated session:
user_id, citizen_id, sender_id and owner_id are never accepted from a client.
Public routes use the Alexander ID; internal UUIDs stay internal.
"""
from fastapi import APIRouter, Depends, Query, Request

from .. import config
from ..db import db
from ..deps import client_ip, get_onboarded_user
from ..errors import citizen_not_found, feature_disabled, invalid_request
from ..models import (
    CitizenTargetRequest, ConnectionRequestPayload, CreateReportRequest, ReportReason,
    RelationshipKind, RelationshipStatus, SendMessageRequest, SocialProfileUpdateRequest, User,
)
from ..services import (
    activity_service, badge_service, citizen_service, messaging_service,
    notification_service, report_service, social_service,
)

citizens_router = APIRouter(prefix="/citizens", tags=["citizens"])
social_router = APIRouter(prefix="/social", tags=["social"])
conversations_router = APIRouter(prefix="/conversations", tags=["messaging"])
messages_router = APIRouter(prefix="/messages", tags=["messaging"])
notifications_router = APIRouter(prefix="/notifications", tags=["notifications"])
activity_router = APIRouter(prefix="/activity", tags=["activity"])


def require_flag(flag: str):
    if not config.FEATURE_FLAGS.get(flag):
        raise feature_disabled()


async def social_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("SOCIAL_ENABLED")
    return user


# ---------------------------------------------------------------------------
# Citizen directory, discovery and public profiles
# ---------------------------------------------------------------------------

@citizens_router.get("")
async def citizen_directory(
    q: str | None = Query(None, max_length=60),
    city: str | None = Query(None, max_length=64),
    title: str | None = Query(None, max_length=40),
    category: str = Query("ALL", max_length=32),
    page: int = Query(1, ge=1),
    page_size: int = Query(config.CITIZEN_PAGE_SIZE, ge=1, le=config.CITIZEN_PAGE_MAX_SIZE),
    user: User = Depends(social_user),
):
    require_flag("CITIZEN_DIRECTORY_ENABLED")
    if q:
        social_service.limit("SEARCH", user.id)
    return await citizen_service.directory(
        user.id, q=q, city=city, title=title, category=category,
        page=page, page_size=page_size,
    )


@citizens_router.get("/discover")
async def discover_citizens(user: User = Depends(social_user)):
    require_flag("CITIZEN_DIRECTORY_ENABLED")
    await citizen_service.touch_presence(user.id)
    return await citizen_service.discover(user.id)


@citizens_router.get("/nearby")
async def nearby_citizens(city: str | None = Query(None, max_length=64),
                          limit: int = Query(config.NEARBY_CITIZEN_LIMIT, ge=1, le=48),
                          user: User = Depends(social_user)):
    """Digital-world proximity only. Alexander never tracks physical location."""
    return await citizen_service.nearby(user.id, city=city, limit=limit)


@citizens_router.get("/{alexander_id}")
async def citizen_profile(alexander_id: str, user: User = Depends(social_user)):
    return await citizen_service.public_profile(alexander_id, viewer_user_id=user.id)


@citizens_router.get("/{alexander_id}/assets")
async def citizen_featured_assets(alexander_id: str, user: User = Depends(social_user)):
    profile = await citizen_service.public_profile(alexander_id, viewer_user_id=user.id)
    return {"items": profile.get("featured_assets") or []}


@citizens_router.get("/{alexander_id}/badges")
async def citizen_badges(alexander_id: str, user: User = Depends(social_user)):
    profile = await citizen_service.public_profile(alexander_id, viewer_user_id=user.id)
    return {"items": profile.get("badges") or []}


@citizens_router.get("/{alexander_id}/activity")
async def citizen_activity(alexander_id: str, page: int = Query(1, ge=1),
                           user: User = Depends(social_user)):
    require_flag("ACTIVITY_ENABLED")
    profile = await citizen_service.public_profile(alexander_id, viewer_user_id=user.id)
    if profile.get("private") or profile.get("limited") or not profile.get("show_activity", True):
        return {"items": [], "page": page, "total": 0, "has_more": False}
    identity = await social_service.resolve_citizen(alexander_id)
    return await activity_service.feed(user.id, actor_user_id=identity["user_id"], page=page)


# ---------------------------------------------------------------------------
# My social profile
# ---------------------------------------------------------------------------

@social_router.get("/me/profile")
async def my_social_profile(user: User = Depends(social_user)):
    await citizen_service.touch_presence(user.id)
    return await citizen_service.my_social_profile(user.id)


@social_router.put("/me/profile")
async def update_my_social_profile(payload: SocialProfileUpdateRequest, request: Request,
                                  user: User = Depends(social_user)):
    social_service.limit("PROFILE_UPDATE", user.id)
    return await citizen_service.update_social_profile(user.id, payload, ip=client_ip(request))


@social_router.get("/overview")
async def social_overview(user: User = Depends(social_user)):
    """Small polling payload for the application shell."""
    await citizen_service.touch_presence(user.id)
    pending = await social_service.pending_connection_requests(user.id, limit=50)
    return {
        "unread_notifications": await notification_service.unread_count(user.id)
        if config.FEATURE_FLAGS.get("NOTIFICATIONS_ENABLED") else 0,
        "unread_messages": await messaging_service.unread_total(user.id)
        if config.FEATURE_FLAGS.get("MESSAGING_ENABLED") else 0,
        "pending_connection_requests": len(pending),
        "counts": await social_service.counts(user.id),
        "feature_flags": {
            key: config.FEATURE_FLAGS.get(key)
            for key in ("SOCIAL_ENABLED", "CITIZEN_DIRECTORY_ENABLED", "MESSAGING_ENABLED",
                        "NOTIFICATIONS_ENABLED", "ACTIVITY_ENABLED")
        },
    }


# ---------------------------------------------------------------------------
# Follow / unfollow
# ---------------------------------------------------------------------------

@social_router.post("/follow")
async def follow_citizen(payload: CitizenTargetRequest, request: Request,
                         user: User = Depends(social_user)):
    social_service.limit("FOLLOW", user.id)
    return await social_service.follow(user.id, payload.alexander_id, ip=client_ip(request))


@social_router.delete("/follow/{alexander_id}")
async def unfollow_citizen(alexander_id: str, request: Request,
                           user: User = Depends(social_user)):
    social_service.limit("FOLLOW", user.id)
    return await social_service.unfollow(user.id, alexander_id, ip=client_ip(request))


@social_router.get("/followers")
async def my_followers(limit: int = Query(50, ge=1, le=100),
                       user: User = Depends(social_user)):
    ids = await social_service.follower_ids(user.id)
    return {"items": await citizen_service.cards_for(ids, user.id, limit=limit),
            "total": len(ids)}


@social_router.get("/following")
async def my_following(limit: int = Query(50, ge=1, le=100),
                       user: User = Depends(social_user)):
    ids = await social_service.following_ids(user.id)
    return {"items": await citizen_service.cards_for(ids, user.id, limit=limit),
            "total": len(ids)}


# ---------------------------------------------------------------------------
# Connections
# ---------------------------------------------------------------------------

@social_router.post("/connections")
async def request_connection(payload: ConnectionRequestPayload, request: Request,
                             user: User = Depends(social_user)):
    social_service.limit("CONNECTION_REQUEST", user.id)
    return await social_service.request_connection(
        user.id, payload.alexander_id, payload.message, ip=client_ip(request)
    )


@social_router.get("/connections")
async def my_connections(limit: int = Query(50, ge=1, le=100),
                         user: User = Depends(social_user)):
    accepted_ids = await social_service.connection_ids(user.id)
    incoming_docs = await social_service.pending_connection_requests(user.id, limit=limit)
    outgoing_docs = await db.relationships.find({
        "kind": RelationshipKind.CONNECTION.value, "status": RelationshipStatus.PENDING.value,
        "actor_user_id": user.id,
    }).sort("created_at", -1).to_list(limit)

    async def request_view(doc: dict, other_user_id: str) -> dict:
        return {
            "connection_id": doc["_id"],
            "message": doc.get("request_message"),
            "requested_at": doc.get("created_at"),
            "citizen": await citizen_service.card(other_user_id, user.id),
        }

    return {
        "connections": await citizen_service.cards_for(accepted_ids, user.id, limit=limit),
        "incoming": [await request_view(d, d["actor_user_id"]) for d in incoming_docs],
        "outgoing": [await request_view(d, d["target_user_id"]) for d in outgoing_docs],
        "total": len(accepted_ids),
    }


@social_router.post("/connections/{relationship_id}/accept")
async def accept_connection(relationship_id: str, request: Request,
                            user: User = Depends(social_user)):
    social_service.limit("CONNECTION_RESPONSE", user.id)
    return await social_service.respond_connection(
        user.id, relationship_id, "ACCEPT", ip=client_ip(request)
    )


@social_router.post("/connections/{relationship_id}/decline")
async def decline_connection(relationship_id: str, request: Request,
                             user: User = Depends(social_user)):
    social_service.limit("CONNECTION_RESPONSE", user.id)
    return await social_service.respond_connection(
        user.id, relationship_id, "DECLINE", ip=client_ip(request)
    )


@social_router.post("/connections/{relationship_id}/cancel")
async def cancel_connection(relationship_id: str, request: Request,
                            user: User = Depends(social_user)):
    social_service.limit("CONNECTION_RESPONSE", user.id)
    return await social_service.cancel_connection(
        user.id, relationship_id, ip=client_ip(request)
    )


@social_router.delete("/connections/{alexander_id}")
async def remove_connection(alexander_id: str, request: Request,
                            user: User = Depends(social_user)):
    return await social_service.remove_connection(user.id, alexander_id, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Blocking and reporting
# ---------------------------------------------------------------------------

@social_router.post("/blocks")
async def block_citizen(payload: CitizenTargetRequest, request: Request,
                        user: User = Depends(social_user)):
    social_service.limit("BLOCK", user.id)
    return await social_service.block(user.id, payload.alexander_id, ip=client_ip(request))


@social_router.delete("/blocks/{alexander_id}")
async def unblock_citizen(alexander_id: str, request: Request,
                          user: User = Depends(social_user)):
    social_service.limit("BLOCK", user.id)
    return await social_service.unblock(user.id, alexander_id, ip=client_ip(request))


@social_router.get("/blocks")
async def my_blocks(user: User = Depends(social_user)):
    return {"items": await social_service.blocked_list(user.id)}


@social_router.post("/reports")
async def create_report(payload: CreateReportRequest, request: Request,
                        user: User = Depends(social_user)):
    social_service.limit("REPORT", user.id)
    return await report_service.create_report(user.id, payload, ip=client_ip(request))


@social_router.get("/reports")
async def my_reports(user: User = Depends(social_user)):
    return await report_service.my_reports(user.id)


@social_router.get("/report-reasons")
async def report_reasons(_: User = Depends(social_user)):
    return {"reasons": [r.value for r in ReportReason]}


# ---------------------------------------------------------------------------
# Messaging (participants only — there is no public message API)
# ---------------------------------------------------------------------------

async def messaging_user(user: User = Depends(social_user)) -> User:
    require_flag("MESSAGING_ENABLED")
    return user


@conversations_router.get("")
async def list_conversations(page: int = Query(1, ge=1),
                             user: User = Depends(messaging_user)):
    await citizen_service.touch_presence(user.id)
    return await messaging_service.list_conversations(user.id, page=page)


@conversations_router.get("/with/{alexander_id}")
async def conversation_with(alexander_id: str, user: User = Depends(messaging_user)):
    return await messaging_service.conversation_with(user.id, alexander_id)


@conversations_router.get("/{conversation_id}")
async def get_conversation(conversation_id: str, user: User = Depends(messaging_user)):
    return await messaging_service.get_conversation(user.id, conversation_id)


@conversations_router.get("/{conversation_id}/messages")
async def conversation_messages(conversation_id: str, page: int = Query(1, ge=1),
                                page_size: int = Query(config.MESSAGE_PAGE_SIZE, ge=1,
                                                       le=config.MESSAGE_PAGE_MAX_SIZE),
                                user: User = Depends(messaging_user)):
    return await messaging_service.messages(user.id, conversation_id, page=page,
                                            page_size=page_size)


@conversations_router.post("/{conversation_id}/read")
async def mark_conversation_read(conversation_id: str, user: User = Depends(messaging_user)):
    await messaging_service.get_conversation(user.id, conversation_id)
    return await messaging_service.mark_read(conversation_id, user.id)


@messages_router.post("")
async def send_message(payload: SendMessageRequest, request: Request,
                       user: User = Depends(messaging_user)):
    if not payload.alexander_id and not payload.conversation_id:
        raise invalid_request("Choose a citizen to message.")
    social_service.limit("MESSAGE", user.id)
    social_service.limit("MESSAGE_BURST", user.id)
    return await messaging_service.send_message(user.id, payload, ip=client_ip(request))


@messages_router.get("/unread-count")
async def unread_messages(user: User = Depends(messaging_user)):
    return {"unread": await messaging_service.unread_total(user.id)}


@messages_router.delete("/{message_id}")
async def delete_message(message_id: str, request: Request,
                         user: User = Depends(messaging_user)):
    return await messaging_service.delete_message(user.id, message_id, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

async def notification_user(user: User = Depends(social_user)) -> User:
    require_flag("NOTIFICATIONS_ENABLED")
    return user


@notifications_router.get("")
async def list_notifications(page: int = Query(1, ge=1),
                             unread_only: bool = Query(False),
                             user: User = Depends(notification_user)):
    return await notification_service.list_for(user.id, page=page, unread_only=unread_only)


@notifications_router.get("/unread-count")
async def unread_notifications(user: User = Depends(notification_user)):
    return {"unread": await notification_service.unread_count(user.id)}


@notifications_router.post("/read-all")
async def mark_all_notifications_read(user: User = Depends(notification_user)):
    return await notification_service.mark_all_read(user.id)


@notifications_router.post("/{notification_id}/read")
async def mark_notification_read(notification_id: str,
                                 user: User = Depends(notification_user)):
    return await notification_service.mark_read(user.id, notification_id)


# ---------------------------------------------------------------------------
# Social activity foundation (chronological, paginated, privacy filtered)
# ---------------------------------------------------------------------------

@activity_router.get("")
async def activity_feed(scope: str = Query("FOLLOWING", max_length=16),
                        page: int = Query(1, ge=1),
                        page_size: int = Query(config.ACTIVITY_PAGE_SIZE, ge=1,
                                               le=config.ACTIVITY_PAGE_MAX_SIZE),
                        user: User = Depends(social_user)):
    require_flag("ACTIVITY_ENABLED")
    scope = scope.upper()
    if scope not in ("FOLLOWING", "WORLD", "ME"):
        scope = "FOLLOWING"
    return await activity_service.feed(user.id, scope=scope, page=page, page_size=page_size)


@activity_router.get("/badges")
async def my_badges(user: User = Depends(social_user)):
    await badge_service.sync(user.id)
    return {"items": await badge_service.badges_for(user.id),
            "definitions": config.BADGE_DEFINITIONS}


_ = citizen_not_found  # raised inside the citizen read model
