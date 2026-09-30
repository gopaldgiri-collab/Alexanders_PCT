"""Alexander messaging — private, participant-only conversations.

The sender is always derived from the authenticated session. There is no public
message API and no endpoint that can read a conversation the caller is not part
of. Message content is never written into audit logs.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    conversation_not_found, interaction_not_allowed, message_not_found,
    messages_not_accepted, self_interaction,
)
from ..models import (
    Conversation, ConversationReadState, ConversationStatus, Message, MessageStatus,
    NotificationType, new_id, pair_key, utcnow_iso,
)
from . import audit_service, notification_service, social_service

logger = logging.getLogger("alexander.messaging")

PREVIEW_LENGTH = 80


def _preview(content: str) -> str:
    text = " ".join((content or "").split())
    return text[:PREVIEW_LENGTH]


async def _get_or_create_conversation(user_a: str, user_b: str) -> Conversation:
    pair = pair_key(user_a, user_b)
    doc = await db.conversations.find_one({"pair": pair})
    if doc:
        return Conversation.from_mongo(doc)
    conversation = Conversation(
        participant_user_ids=sorted([user_a, user_b]), pair=pair,
    )
    try:
        await db.conversations.insert_one(conversation.to_mongo())
    except DuplicateKeyError:
        conversation = Conversation.from_mongo(await db.conversations.find_one({"pair": pair}))
    return conversation


async def _require_participant(conversation_id: str, user_id: str) -> Conversation:
    doc = await db.conversations.find_one({
        "_id": conversation_id, "participant_user_ids": user_id,
    })
    if not doc:
        # Never distinguishes "not yours" from "does not exist" (no IDOR signal).
        raise conversation_not_found()
    return Conversation.from_mongo(doc)


def _other_participant(conversation: Conversation, user_id: str) -> str | None:
    for participant in conversation.participant_user_ids:
        if participant != user_id:
            return participant
    return None


async def _read_state(conversation_id: str, user_id: str) -> dict:
    doc = await db.conversation_read_states.find_one({
        "conversation_id": conversation_id, "user_id": user_id,
    })
    return doc or {}


async def _unread_for(conversation_id: str, user_id: str) -> int:
    state = await _read_state(conversation_id, user_id)
    query: dict = {"conversation_id": conversation_id, "sender_user_id": {"$ne": user_id},
                   "status": MessageStatus.ACTIVE.value}
    last_read = state.get("last_read_at")
    if last_read:
        query["created_at"] = {"$gt": last_read}
    return await db.messages.count_documents(query)


async def unread_total(user_id: str) -> int:
    docs = await db.conversations.find(
        {"participant_user_ids": user_id, "last_message_at": {"$ne": None}}, {"_id": 1}
    ).sort("last_message_at", -1).to_list(100)
    total = 0
    for doc in docs:
        total += await _unread_for(doc["_id"], user_id)
    return total


def message_view(doc: dict, viewer_user_id: str) -> dict:
    deleted = doc.get("status") == MessageStatus.DELETED.value
    return {
        "message_id": doc["_id"],
        "conversation_id": doc["conversation_id"],
        "mine": doc["sender_user_id"] == viewer_user_id,
        "content": None if deleted else doc.get("content"),
        "deleted": deleted,
        "created_at": doc.get("created_at"),
        "edited_at": doc.get("edited_at"),
        # Reactions are aggregated; only the viewer's own reaction is identified.
        "reactions": {} if deleted else _reaction_counts(doc.get("reactions") or {}),
        "my_reaction": None if deleted else (doc.get("reactions") or {}).get(viewer_user_id),
    }


ALLOWED_REACTIONS = ["❤️", "😂", "😮", "👍", "🔥", "🙏"]


def _reaction_counts(reactions: dict) -> dict:
    counts: dict = {}
    for emoji in reactions.values():
        counts[emoji] = counts.get(emoji, 0) + 1
    return counts


async def react(user_id: str, message_id: str, emoji: str | None) -> dict:
    """Participants only. `emoji=None` removes the viewer's reaction."""
    doc = await db.messages.find_one({"_id": message_id})
    if not doc or doc.get("status") == MessageStatus.DELETED.value:
        raise message_not_found()
    raw = await db.conversations.find_one({"_id": doc["conversation_id"]}, {"kind": 1,
                                                                          "experience_id": 1})
    if (raw or {}).get("kind") == "EXPERIENCE":
        # Experience group chat: membership comes from the experience itself.
        from . import experience_service
        await experience_service.require_member(user_id, raw["experience_id"])
        if await social_service.is_blocked(user_id, doc["sender_user_id"]):
            raise interaction_not_allowed()
    else:
        conversation = await _require_participant(doc["conversation_id"], user_id)
        other = _other_participant(conversation, user_id)
        if other and await social_service.is_blocked(user_id, other):
            raise interaction_not_allowed()
    social_service.limit("reaction", user_id)
    if emoji:
        if emoji not in ALLOWED_REACTIONS:
            raise messages_not_accepted()
        await db.messages.update_one({"_id": message_id},
                                     {"$set": {f"reactions.{user_id}": emoji}})
    else:
        await db.messages.update_one({"_id": message_id},
                                     {"$unset": {f"reactions.{user_id}": ""}})
    return message_view(await db.messages.find_one({"_id": message_id}), user_id)


async def set_muted(user_id: str, conversation_id: str, muted: bool) -> dict:
    await _require_participant(conversation_id, user_id)
    await db.conversation_read_states.update_one(
        {"conversation_id": conversation_id, "user_id": user_id},
        {"$set": {"muted": bool(muted), "updated_at": utcnow_iso()},
         "$setOnInsert": {"_id": new_id(), "created_at": utcnow_iso()}},
        upsert=True,
    )
    return {"conversation_id": conversation_id, "muted": bool(muted)}


async def is_muted(user_id: str, conversation_id: str) -> bool:
    state = await db.conversation_read_states.find_one(
        {"conversation_id": conversation_id, "user_id": user_id}, {"muted": 1})
    return bool((state or {}).get("muted"))


async def send_message(sender_user_id: str, payload, ip: str | None = None) -> dict:
    from . import citizen_service

    if payload.conversation_id:
        conversation = await _require_participant(payload.conversation_id, sender_user_id)
        recipient_user_id = _other_participant(conversation, sender_user_id)
        if not recipient_user_id:
            raise conversation_not_found()
    elif payload.alexander_id:
        identity = await social_service.resolve_citizen(payload.alexander_id)
        recipient_user_id = identity["user_id"]
        if recipient_user_id == sender_user_id:
            raise self_interaction("You cannot message yourself.")
        conversation = await _get_or_create_conversation(sender_user_id, recipient_user_id)
    else:
        raise conversation_not_found()

    if recipient_user_id == sender_user_id:
        raise self_interaction("You cannot message yourself.")
    if await social_service.is_blocked(sender_user_id, recipient_user_id):
        raise interaction_not_allowed()
    if conversation.status == ConversationStatus.RESTRICTED.value:
        raise messages_not_accepted()
    if not await social_service.can_message(sender_user_id, recipient_user_id):
        raise messages_not_accepted()

    content = (payload.content or "").replace("\r\n", "\n").strip()[:config.MESSAGE_MAX_LENGTH]
    if not content:
        raise messages_not_accepted()

    message = Message(
        conversation_id=conversation.id,
        sender_user_id=sender_user_id,
        content=content,
        client_reference=payload.client_reference,
    )
    try:
        await db.messages.insert_one(message.to_mongo())
    except DuplicateKeyError:
        existing = await db.messages.find_one({
            "conversation_id": conversation.id, "sender_user_id": sender_user_id,
            "client_reference": payload.client_reference,
        })
        if existing:
            return {"message": message_view(existing, sender_user_id),
                    "conversation_id": conversation.id, "duplicate": True}
        raise

    now = message.created_at
    await db.conversations.update_one(
        {"_id": conversation.id},
        {"$set": {"last_message_at": now, "last_message_preview": _preview(content),
                  "last_message_sender_id": sender_user_id, "updated_at": now},
         "$inc": {"message_count": 1}},
    )
    await mark_read(conversation.id, sender_user_id)

    sender_alexander_id = await social_service.alexander_id_of(sender_user_id)
    if not await is_muted(recipient_user_id, conversation.id):
        await notification_service.create(
            recipient_user_id=recipient_user_id,
            notification_type=NotificationType.NEW_MESSAGE.value,
            actor_user_id=sender_user_id, target_type="CONVERSATION", target_id=conversation.id,
            message=f"{sender_alexander_id} sent you a message.",
            event_key=f"NEW_MESSAGE:{conversation.id}:{recipient_user_id}", refresh=True,
        )
    # Content is deliberately excluded from the audit trail.
    await audit_service.record(
        audit_service.MESSAGE_SENT, actor_user_id=sender_user_id,
        target_user_id=recipient_user_id,
        metadata={"conversation_id": conversation.id, "length": len(content)}, ip=ip,
    )
    await citizen_service.touch_presence(sender_user_id)

    return {"message": message_view(message.to_mongo(), sender_user_id),
            "conversation_id": conversation.id, "duplicate": False}


async def conversation_view(doc: dict, viewer_user_id: str) -> dict:
    from . import citizen_service

    conversation = Conversation.from_mongo(doc)
    other = _other_participant(conversation, viewer_user_id)
    citizen = await citizen_service.card(other, viewer_user_id) if other else None
    restricted = conversation.status == ConversationStatus.RESTRICTED.value or \
        (other and await social_service.is_blocked(viewer_user_id, other))
    return {
        "conversation_id": conversation.id,
        "citizen": citizen,
        "last_message_preview": conversation.last_message_preview,
        "last_message_at": conversation.last_message_at,
        "last_message_mine": conversation.last_message_sender_id == viewer_user_id,
        "message_count": conversation.message_count,
        "unread": await _unread_for(conversation.id, viewer_user_id),
        "restricted": bool(restricted),
        "muted": await is_muted(viewer_user_id, conversation.id),
        "can_message": (not restricted) and bool(other) and
        await social_service.can_message(viewer_user_id, other),
    }


async def list_conversations(user_id: str, *, page: int = 1,
                             page_size: int = config.CONVERSATION_PAGE_SIZE) -> dict:
    page_size = max(1, min(page_size, config.CONVERSATION_PAGE_MAX_SIZE))
    page = max(1, page)
    query = {"participant_user_ids": user_id, "message_count": {"$gt": 0}}
    total = await db.conversations.count_documents(query)
    docs = await db.conversations.find(query).sort("last_message_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    return {
        "items": [await conversation_view(d, user_id) for d in docs],
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": (page - 1) * page_size + len(docs) < total,
        "unread_total": await unread_total(user_id),
        "message_max_length": config.MESSAGE_MAX_LENGTH,
    }


async def get_conversation(user_id: str, conversation_id: str) -> dict:
    conversation = await _require_participant(conversation_id, user_id)
    doc = await db.conversations.find_one({"_id": conversation.id})
    return await conversation_view(doc, user_id)


async def conversation_with(user_id: str, alexander_id: str) -> dict:
    """Opens (without creating messages) the private thread with one citizen."""
    identity = await social_service.resolve_citizen(alexander_id)
    other = identity["user_id"]
    if other == user_id:
        raise self_interaction("You cannot message yourself.")
    if await social_service.is_blocked(user_id, other):
        raise interaction_not_allowed()
    conversation = await _get_or_create_conversation(user_id, other)
    doc = await db.conversations.find_one({"_id": conversation.id})
    return await conversation_view(doc, user_id)


async def messages(user_id: str, conversation_id: str, *, page: int = 1,
                   page_size: int = config.MESSAGE_PAGE_SIZE) -> dict:
    await _require_participant(conversation_id, user_id)
    page_size = max(1, min(page_size, config.MESSAGE_PAGE_MAX_SIZE))
    page = max(1, page)
    query = {"conversation_id": conversation_id}
    total = await db.messages.count_documents(query)
    docs = await db.messages.find(query).sort("created_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    docs.reverse()
    await mark_read(conversation_id, user_id)
    return {
        "items": [message_view(d, user_id) for d in docs],
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": page * page_size < total,
        "message_max_length": config.MESSAGE_MAX_LENGTH,
    }


async def mark_read(conversation_id: str, user_id: str) -> dict:
    now = utcnow_iso()
    latest = await db.messages.find_one(
        {"conversation_id": conversation_id}, sort=[("created_at", -1)]
    )
    state = ConversationReadState(conversation_id=conversation_id, user_id=user_id)
    await db.conversation_read_states.update_one(
        {"conversation_id": conversation_id, "user_id": user_id},
        {"$setOnInsert": {"_id": state.id, "created_at": now},
         "$set": {"last_read_at": now,
                  "last_read_message_id": latest["_id"] if latest else None,
                  "updated_at": now}},
        upsert=True,
    )
    await db.notifications.update_many(
        {"recipient_user_id": user_id, "notification_type": NotificationType.NEW_MESSAGE.value,
         "target_id": conversation_id, "read": False},
        {"$set": {"read": True, "read_at": now, "updated_at": now}},
    )
    return {"conversation_id": conversation_id, "unread": 0}


async def delete_message(user_id: str, message_id: str, ip: str | None = None) -> dict:
    """Soft deletion only — moderation references must survive."""
    doc = await db.messages.find_one({"_id": message_id})
    if not doc or doc.get("sender_user_id") != user_id:
        raise message_not_found()
    now = utcnow_iso()
    await db.messages.update_one(
        {"_id": message_id},
        {"$set": {"status": MessageStatus.DELETED.value, "deleted_at": now, "updated_at": now}},
    )
    await audit_service.record(
        audit_service.MESSAGE_DELETED, actor_user_id=user_id,
        metadata={"conversation_id": doc["conversation_id"], "message_id": message_id}, ip=ip,
    )
    return {"message_id": message_id, "deleted": True}
