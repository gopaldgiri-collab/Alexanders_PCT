"""Social relationships: FOLLOWING / FOLLOWER / CONNECTION / BLOCKED.

One reusable relationship system, one record per (kind, actor, target), enforced
by unique database indexes so duplicate active requests are impossible even
under concurrent requests.

Nothing in this module touches wallets, ALEX, ownership, marketplace settlement
or world entities. Social relationships have no financial consequences.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    already_following, citizen_not_found, connection_exists, connection_not_found,
    connection_not_pending, connections_not_accepted, interaction_not_allowed,
    not_following, self_interaction,
)
from ..models import (
    ActivityVisibility, ConversationStatus, NotificationType, Relationship, RelationshipKind,
    RelationshipStatus, pair_key, utcnow_iso,
)
from ..security import rate_limit
from . import audit_service, notification_service

logger = logging.getLogger("alexander.social")

ACTIVE_CONNECTION_STATES = [RelationshipStatus.PENDING.value, RelationshipStatus.ACCEPTED.value]


def limit(action: str, user_id: str):
    """Configurable, server-side abuse protection. Limits are never exposed."""
    rule = config.SOCIAL_RATE_LIMITS.get(action)
    if not rule:
        return
    count, window = rule
    rate_limit(f"social:{action}:{user_id}", limit=count, window_seconds=window)


# ---------------------------------------------------------------------------
# Identity resolution
# ---------------------------------------------------------------------------

async def resolve_citizen(alexander_id: str) -> dict:
    """Public identity -> internal user id. Never the other way around."""
    identity = await db.alexander_identities.find_one({"alexander_id": alexander_id})
    if not identity:
        raise citizen_not_found()
    user = await db.users.find_one({"_id": identity["user_id"]}, {"status": 1})
    if not user or user.get("status") != "ACTIVE":
        raise citizen_not_found()
    return identity


async def alexander_id_of(user_id: str) -> str | None:
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    return identity.get("alexander_id") if identity else None


# ---------------------------------------------------------------------------
# Blocking (checked in every discovery, search and interaction path)
# ---------------------------------------------------------------------------

async def blocked_user_ids(user_id: str) -> set[str]:
    docs = await db.relationships.find(
        {"kind": RelationshipKind.BLOCK.value, "status": RelationshipStatus.ACTIVE.value,
         "$or": [{"actor_user_id": user_id}, {"target_user_id": user_id}]},
        {"actor_user_id": 1, "target_user_id": 1},
    ).to_list(2000)
    ids: set[str] = set()
    for doc in docs:
        ids.add(doc["actor_user_id"])
        ids.add(doc["target_user_id"])
    ids.discard(user_id)
    return ids


async def is_blocked(user_a: str, user_b: str) -> bool:
    if user_a == user_b:
        return False
    doc = await db.relationships.find_one({
        "kind": RelationshipKind.BLOCK.value, "status": RelationshipStatus.ACTIVE.value,
        "$or": [
            {"actor_user_id": user_a, "target_user_id": user_b},
            {"actor_user_id": user_b, "target_user_id": user_a},
        ],
    }, {"_id": 1})
    return doc is not None


async def has_blocked(actor_user_id: str, target_user_id: str) -> bool:
    doc = await db.relationships.find_one({
        "kind": RelationshipKind.BLOCK.value, "status": RelationshipStatus.ACTIVE.value,
        "actor_user_id": actor_user_id, "target_user_id": target_user_id,
    }, {"_id": 1})
    return doc is not None


async def is_demo_user(user_id: str) -> bool:
    """Starter demo members are fictional: no connections, messages, invites or interest."""
    doc = await db.users.find_one({"_id": user_id}, {"is_demo": 1})
    return bool((doc or {}).get("is_demo"))


async def require_interactable(viewer_user_id: str, target_user_id: str):
    """Generic restriction — deliberately reveals nothing about the block."""
    if viewer_user_id == target_user_id:
        raise self_interaction()
    if await is_blocked(viewer_user_id, target_user_id):
        raise interaction_not_allowed()


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------

async def is_following(actor_user_id: str, target_user_id: str) -> bool:
    doc = await db.relationships.find_one({
        "kind": RelationshipKind.FOLLOW.value, "actor_user_id": actor_user_id,
        "target_user_id": target_user_id, "status": RelationshipStatus.ACTIVE.value,
    }, {"_id": 1})
    return doc is not None


async def following_ids(user_id: str, limit: int = 2000) -> list[str]:
    docs = await db.relationships.find(
        {"kind": RelationshipKind.FOLLOW.value, "actor_user_id": user_id,
         "status": RelationshipStatus.ACTIVE.value},
        {"target_user_id": 1},
    ).to_list(limit)
    return [d["target_user_id"] for d in docs]


async def follower_ids(user_id: str, limit: int = 2000) -> list[str]:
    docs = await db.relationships.find(
        {"kind": RelationshipKind.FOLLOW.value, "target_user_id": user_id,
         "status": RelationshipStatus.ACTIVE.value},
        {"actor_user_id": 1},
    ).to_list(limit)
    return [d["actor_user_id"] for d in docs]


async def connection_record(user_a: str, user_b: str) -> dict | None:
    return await db.relationships.find_one({
        "kind": RelationshipKind.CONNECTION.value, "pair": pair_key(user_a, user_b),
    })


async def are_connected(user_a: str, user_b: str) -> bool:
    if user_a == user_b:
        return True
    record = await connection_record(user_a, user_b)
    return bool(record) and record.get("status") == RelationshipStatus.ACCEPTED.value


async def connection_ids(user_id: str, limit: int = 2000) -> list[str]:
    docs = await db.relationships.find(
        {"kind": RelationshipKind.CONNECTION.value, "status": RelationshipStatus.ACCEPTED.value,
         "$or": [{"actor_user_id": user_id}, {"target_user_id": user_id}]},
        {"actor_user_id": 1, "target_user_id": 1},
    ).to_list(limit)
    out = []
    for doc in docs:
        other = doc["target_user_id"] if doc["actor_user_id"] == user_id else doc["actor_user_id"]
        out.append(other)
    return out


async def counts(user_id: str) -> dict:
    return {
        "followers": await db.relationships.count_documents({
            "kind": RelationshipKind.FOLLOW.value, "target_user_id": user_id,
            "status": RelationshipStatus.ACTIVE.value}),
        "following": await db.relationships.count_documents({
            "kind": RelationshipKind.FOLLOW.value, "actor_user_id": user_id,
            "status": RelationshipStatus.ACTIVE.value}),
        "connections": await db.relationships.count_documents({
            "kind": RelationshipKind.CONNECTION.value,
            "status": RelationshipStatus.ACCEPTED.value,
            "$or": [{"actor_user_id": user_id}, {"target_user_id": user_id}]}),
    }


async def can_send_connection_request(viewer_user_id: str, target_user_id: str) -> bool:
    from . import citizen_service
    if await is_demo_user(target_user_id):
        return False
    settings = await citizen_service.read_settings(target_user_id)
    permission = settings.allow_connection_requests or config.DEFAULT_CONNECTION_PERMISSION
    if permission == "NOBODY":
        return False
    if permission == "CONNECTIONS_OF_CONNECTIONS":
        mine = set(await connection_ids(viewer_user_id))
        theirs = set(await connection_ids(target_user_id))
        return bool(mine & theirs)
    return True


async def can_message(viewer_user_id: str, target_user_id: str) -> bool:
    from . import citizen_service
    if viewer_user_id == target_user_id:
        return False
    if await is_blocked(viewer_user_id, target_user_id):
        return False
    if await is_demo_user(target_user_id) or await is_demo_user(viewer_user_id):
        return False
    settings = await citizen_service.read_settings(target_user_id)
    permission = settings.allow_messages_from or config.DEFAULT_MESSAGE_PERMISSION
    if permission == "NOBODY":
        return False
    if permission == "CONNECTIONS_ONLY":
        if await are_connected(viewer_user_id, target_user_id):
            return True
        # Dating layer: a mutual match (INTEREST both ways) opens the conversation.
        from . import dating_service
        return await dating_service.is_matched(viewer_user_id, target_user_id)
    return True


async def relationship_state(viewer_user_id: str | None, target_user_id: str) -> dict:
    """Drives the profile action buttons. Always derived server-side."""
    if not viewer_user_id:
        return {"is_self": False}
    if viewer_user_id == target_user_id:
        return {"is_self": True, "following": False, "followed_by": False,
                "connection_status": None, "connection_id": None, "blocked": False,
                "can_follow": False, "can_connect": False, "can_message": False}

    blocked_by_viewer = await has_blocked(viewer_user_id, target_user_id)
    restricted = await is_blocked(viewer_user_id, target_user_id)
    record = await connection_record(viewer_user_id, target_user_id)
    status = None
    if record and record.get("status") == RelationshipStatus.ACCEPTED.value:
        status = "ACCEPTED"
    elif record and record.get("status") == RelationshipStatus.PENDING.value:
        status = "PENDING_OUTGOING" if record["actor_user_id"] == viewer_user_id \
            else "PENDING_INCOMING"

    return {
        "is_self": False,
        "following": await is_following(viewer_user_id, target_user_id),
        "followed_by": await is_following(target_user_id, viewer_user_id),
        "connection_status": status,
        "connection_id": record["_id"] if record and status else None,
        "blocked": blocked_by_viewer,
        "can_follow": not restricted,
        "can_connect": (not restricted) and status is None and
        await can_send_connection_request(viewer_user_id, target_user_id),
        "can_message": await can_message(viewer_user_id, target_user_id),
    }


# ---------------------------------------------------------------------------
# Follow / unfollow
# ---------------------------------------------------------------------------

async def follow(viewer_user_id: str, alexander_id: str, ip: str | None = None) -> dict:
    identity = await resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    await require_interactable(viewer_user_id, target_user_id)

    if await is_following(viewer_user_id, target_user_id):
        raise already_following()

    now = utcnow_iso()
    relationship = Relationship(
        kind=RelationshipKind.FOLLOW.value, actor_user_id=viewer_user_id,
        target_user_id=target_user_id, status=RelationshipStatus.ACTIVE.value,
    )
    # Upsert keeps the unique index authoritative while staying idempotent.
    await db.relationships.update_one(
        {"kind": RelationshipKind.FOLLOW.value, "actor_user_id": viewer_user_id,
         "target_user_id": target_user_id},
        {"$setOnInsert": {"_id": relationship.id, "created_at": now},
         "$set": {"status": RelationshipStatus.ACTIVE.value, "ended_at": None,
                  "updated_at": now}},
        upsert=True,
    )

    viewer_alexander_id = await alexander_id_of(viewer_user_id)
    await notification_service.create(
        recipient_user_id=target_user_id,
        notification_type=NotificationType.NEW_FOLLOWER.value,
        actor_user_id=viewer_user_id, target_type="CITIZEN", target_id=viewer_alexander_id,
        message=f"{viewer_alexander_id} started following your digital life.",
        event_key=f"FOLLOW:{viewer_user_id}:{target_user_id}", refresh=True,
    )
    await audit_service.record(
        audit_service.FOLLOW_CREATED, actor_user_id=viewer_user_id,
        target_user_id=target_user_id, metadata={"alexander_id": alexander_id}, ip=ip,
    )
    return await relationship_state(viewer_user_id, target_user_id)


async def unfollow(viewer_user_id: str, alexander_id: str, ip: str | None = None) -> dict:
    identity = await resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    if viewer_user_id == target_user_id:
        raise self_interaction()

    now = utcnow_iso()
    result = await db.relationships.update_one(
        {"kind": RelationshipKind.FOLLOW.value, "actor_user_id": viewer_user_id,
         "target_user_id": target_user_id, "status": RelationshipStatus.ACTIVE.value},
        {"$set": {"status": RelationshipStatus.REMOVED.value, "ended_at": now,
                  "updated_at": now}},
    )
    if result.matched_count == 0:
        raise not_following()
    await audit_service.record(
        audit_service.FOLLOW_REMOVED, actor_user_id=viewer_user_id,
        target_user_id=target_user_id, metadata={"alexander_id": alexander_id}, ip=ip,
    )
    return await relationship_state(viewer_user_id, target_user_id)


# ---------------------------------------------------------------------------
# Connections (mutual, with an explicit request workflow)
# ---------------------------------------------------------------------------

async def request_connection(viewer_user_id: str, alexander_id: str,
                             message: str | None = None, ip: str | None = None) -> dict:
    identity = await resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    await require_interactable(viewer_user_id, target_user_id)

    if not await can_send_connection_request(viewer_user_id, target_user_id):
        raise connections_not_accepted()

    now = utcnow_iso()
    existing = await connection_record(viewer_user_id, target_user_id)
    if existing:
        status = existing.get("status")
        if status == RelationshipStatus.ACCEPTED.value:
            raise connection_exists("You are already connected with this citizen.")
        if status == RelationshipStatus.PENDING.value:
            if existing["actor_user_id"] == viewer_user_id:
                raise connection_exists("Your connection request is already pending.")
            # They requested first: responding with a request means accepting.
            return await respond_connection(viewer_user_id, existing["_id"], "ACCEPT", ip=ip)
        await db.relationships.update_one(
            {"_id": existing["_id"]},
            {"$set": {"actor_user_id": viewer_user_id, "target_user_id": target_user_id,
                      "status": RelationshipStatus.PENDING.value,
                      "request_message": (message or "").strip() or None,
                      "responded_at": None, "ended_at": None, "updated_at": now}},
        )
        relationship_id = existing["_id"]
    else:
        relationship = Relationship(
            kind=RelationshipKind.CONNECTION.value,
            actor_user_id=viewer_user_id,
            target_user_id=target_user_id,
            status=RelationshipStatus.PENDING.value,
            pair=pair_key(viewer_user_id, target_user_id),
            request_message=(message or "").strip() or None,
        )
        try:
            await db.relationships.insert_one(relationship.to_mongo())
        except DuplicateKeyError:
            # Concurrent request for the same pair — fall back to the stored record.
            return await request_connection(viewer_user_id, alexander_id, message, ip=ip)
        relationship_id = relationship.id

    viewer_alexander_id = await alexander_id_of(viewer_user_id)
    await notification_service.create(
        recipient_user_id=target_user_id,
        notification_type=NotificationType.CONNECTION_REQUEST.value,
        actor_user_id=viewer_user_id, target_type="CONNECTION", target_id=relationship_id,
        message=f"{viewer_alexander_id} would like to connect.",
        event_key=f"CONNECTION_REQUEST:{relationship_id}", refresh=True,
        metadata={"alexander_id": viewer_alexander_id},
    )
    await audit_service.record(
        audit_service.CONNECTION_REQUESTED, actor_user_id=viewer_user_id,
        target_user_id=target_user_id,
        metadata={"relationship_id": relationship_id, "alexander_id": alexander_id}, ip=ip,
    )
    return await relationship_state(viewer_user_id, target_user_id)


async def respond_connection(viewer_user_id: str, relationship_id: str, action: str,
                             ip: str | None = None) -> dict:
    record = await db.relationships.find_one({
        "_id": relationship_id, "kind": RelationshipKind.CONNECTION.value,
    })
    if not record or record.get("target_user_id") != viewer_user_id:
        raise connection_not_found()
    if record.get("status") != RelationshipStatus.PENDING.value:
        raise connection_not_pending()

    requester_user_id = record["actor_user_id"]
    if await is_blocked(viewer_user_id, requester_user_id):
        raise interaction_not_allowed()

    now = utcnow_iso()
    accepted = action == "ACCEPT"
    await db.relationships.update_one(
        {"_id": relationship_id, "status": RelationshipStatus.PENDING.value},
        {"$set": {
            "status": RelationshipStatus.ACCEPTED.value if accepted
            else RelationshipStatus.DECLINED.value,
            "responded_at": now, "updated_at": now,
        }},
    )

    viewer_alexander_id = await alexander_id_of(viewer_user_id)
    if accepted:
        await notification_service.create(
            recipient_user_id=requester_user_id,
            notification_type=NotificationType.CONNECTION_ACCEPTED.value,
            actor_user_id=viewer_user_id, target_type="CITIZEN", target_id=viewer_alexander_id,
            message=f"{viewer_alexander_id} accepted your connection request.",
            event_key=f"CONNECTION_ACCEPTED:{relationship_id}",
            metadata={"alexander_id": viewer_alexander_id},
        )
    await audit_service.record(
        audit_service.CONNECTION_ACCEPTED if accepted else audit_service.CONNECTION_DECLINED,
        actor_user_id=viewer_user_id, target_user_id=requester_user_id,
        metadata={"relationship_id": relationship_id}, ip=ip,
    )
    return await relationship_state(viewer_user_id, requester_user_id)


async def cancel_connection(viewer_user_id: str, relationship_id: str,
                            ip: str | None = None) -> dict:
    record = await db.relationships.find_one({
        "_id": relationship_id, "kind": RelationshipKind.CONNECTION.value,
    })
    if not record or record.get("actor_user_id") != viewer_user_id:
        raise connection_not_found()
    if record.get("status") != RelationshipStatus.PENDING.value:
        raise connection_not_pending()

    now = utcnow_iso()
    await db.relationships.update_one(
        {"_id": relationship_id, "status": RelationshipStatus.PENDING.value},
        {"$set": {"status": RelationshipStatus.CANCELLED.value, "ended_at": now,
                  "updated_at": now}},
    )
    await db.notifications.delete_many({"event_key": f"CONNECTION_REQUEST:{relationship_id}"})
    await audit_service.record(
        audit_service.CONNECTION_CANCELLED, actor_user_id=viewer_user_id,
        target_user_id=record["target_user_id"],
        metadata={"relationship_id": relationship_id}, ip=ip,
    )
    return await relationship_state(viewer_user_id, record["target_user_id"])


async def remove_connection(viewer_user_id: str, alexander_id: str,
                            ip: str | None = None) -> dict:
    identity = await resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    record = await connection_record(viewer_user_id, target_user_id)
    if not record or record.get("status") != RelationshipStatus.ACCEPTED.value:
        raise connection_not_found()

    now = utcnow_iso()
    await db.relationships.update_one(
        {"_id": record["_id"]},
        {"$set": {"status": RelationshipStatus.REMOVED.value, "ended_at": now,
                  "updated_at": now}},
    )
    await audit_service.record(
        audit_service.CONNECTION_REMOVED, actor_user_id=viewer_user_id,
        target_user_id=target_user_id, metadata={"relationship_id": record["_id"]}, ip=ip,
    )
    return await relationship_state(viewer_user_id, target_user_id)


async def pending_connection_requests(user_id: str, limit: int = 50) -> list[dict]:
    docs = await db.relationships.find({
        "kind": RelationshipKind.CONNECTION.value, "status": RelationshipStatus.PENDING.value,
        "target_user_id": user_id,
    }).sort("created_at", -1).to_list(limit)
    blocked = await blocked_user_ids(user_id)
    return [d for d in docs if d["actor_user_id"] not in blocked]


# ---------------------------------------------------------------------------
# Blocking
# ---------------------------------------------------------------------------

async def block(viewer_user_id: str, alexander_id: str, ip: str | None = None) -> dict:
    identity = await resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    if viewer_user_id == target_user_id:
        raise self_interaction("You cannot block yourself.")

    now = utcnow_iso()
    relationship = Relationship(
        kind=RelationshipKind.BLOCK.value, actor_user_id=viewer_user_id,
        target_user_id=target_user_id,
    )
    await db.relationships.update_one(
        {"kind": RelationshipKind.BLOCK.value, "actor_user_id": viewer_user_id,
         "target_user_id": target_user_id},
        {"$setOnInsert": {"_id": relationship.id, "created_at": now},
         "$set": {"status": RelationshipStatus.ACTIVE.value, "ended_at": None,
                  "updated_at": now}},
        upsert=True,
    )

    # Blocking disables the relationship, messaging and social prompts.
    await db.relationships.update_many(
        {"kind": RelationshipKind.FOLLOW.value,
         "$or": [{"actor_user_id": viewer_user_id, "target_user_id": target_user_id},
                 {"actor_user_id": target_user_id, "target_user_id": viewer_user_id}],
         "status": RelationshipStatus.ACTIVE.value},
        {"$set": {"status": RelationshipStatus.REMOVED.value, "ended_at": now,
                  "updated_at": now}},
    )
    await db.relationships.update_many(
        {"kind": RelationshipKind.CONNECTION.value,
         "pair": pair_key(viewer_user_id, target_user_id),
         "status": {"$in": ACTIVE_CONNECTION_STATES}},
        {"$set": {"status": RelationshipStatus.REMOVED.value, "ended_at": now,
                  "updated_at": now}},
    )
    await db.relationships.update_many(
        {"kind": {"$in": [RelationshipKind.INTEREST.value]},
         "$or": [{"actor_user_id": viewer_user_id, "target_user_id": target_user_id},
                 {"actor_user_id": target_user_id, "target_user_id": viewer_user_id}],
         "status": RelationshipStatus.ACTIVE.value},
        {"$set": {"status": RelationshipStatus.REMOVED.value, "ended_at": now,
                  "updated_at": now}},
    )
    await db.experience_invitations.update_many(
        {"$or": [{"inviter_user_id": viewer_user_id, "invitee_user_id": target_user_id},
                 {"inviter_user_id": target_user_id, "invitee_user_id": viewer_user_id}],
         "status": "PENDING"},
        {"$set": {"status": "CANCELLED", "updated_at": now}},
    )
    await db.conversations.update_one(
        {"pair": pair_key(viewer_user_id, target_user_id)},
        {"$set": {"status": ConversationStatus.RESTRICTED.value, "updated_at": now}},
    )
    await notification_service.remove_between(viewer_user_id, target_user_id)

    await audit_service.record(
        audit_service.CITIZEN_BLOCKED, actor_user_id=viewer_user_id,
        target_user_id=target_user_id, metadata={"alexander_id": alexander_id}, ip=ip,
    )
    return await relationship_state(viewer_user_id, target_user_id)


async def unblock(viewer_user_id: str, alexander_id: str, ip: str | None = None) -> dict:
    identity = await db.alexander_identities.find_one({"alexander_id": alexander_id})
    if not identity:
        raise citizen_not_found()
    target_user_id = identity["user_id"]
    now = utcnow_iso()
    await db.relationships.update_one(
        {"kind": RelationshipKind.BLOCK.value, "actor_user_id": viewer_user_id,
         "target_user_id": target_user_id, "status": RelationshipStatus.ACTIVE.value},
        {"$set": {"status": RelationshipStatus.REMOVED.value, "ended_at": now,
                  "updated_at": now}},
    )
    if not await is_blocked(viewer_user_id, target_user_id):
        await db.conversations.update_one(
            {"pair": pair_key(viewer_user_id, target_user_id),
             "status": ConversationStatus.RESTRICTED.value},
            {"$set": {"status": ConversationStatus.ACTIVE.value, "updated_at": now}},
        )
    await audit_service.record(
        audit_service.CITIZEN_UNBLOCKED, actor_user_id=viewer_user_id,
        target_user_id=target_user_id, metadata={"alexander_id": alexander_id}, ip=ip,
    )
    return await relationship_state(viewer_user_id, target_user_id)


async def blocked_list(user_id: str, limit: int = 100) -> list[dict]:
    docs = await db.relationships.find({
        "kind": RelationshipKind.BLOCK.value, "actor_user_id": user_id,
        "status": RelationshipStatus.ACTIVE.value,
    }).sort("created_at", -1).to_list(limit)
    out = []
    for doc in docs:
        out.append({
            "alexander_id": await alexander_id_of(doc["target_user_id"]),
            "blocked_at": doc.get("created_at"),
        })
    return [entry for entry in out if entry["alexander_id"]]


_ = ActivityVisibility  # activity visibility is applied in activity_service
