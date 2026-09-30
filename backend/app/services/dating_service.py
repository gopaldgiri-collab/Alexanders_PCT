"""Opt-in dating layer on the one authoritative relationship graph.

INTEREST (one-way, private to the actor) -> mutual INTEREST = MATCHED ->
CONNECTED (the existing Phase 5 connection workflow). There is no second social
graph: interest and passes are `relationships` rows with kind INTEREST / PASS,
protected by the existing unique (kind, actor, target) index.
"""
from .. import config
from ..db import db
from ..errors import interaction_not_allowed, invalid_request, self_interaction
from ..models import (
    DatingProfile, NotificationType, RelationshipKind, RelationshipStatus, utcnow_iso,
)
from ..security import rate_limit
from . import audit_service, notification_service, profile_service, social_service


def _limit(action: str, user_id: str):
    rule = config.SOCIAL_SAFETY_RATE_LIMITS.get(action)
    if rule:
        rate_limit(f"people:{action}:{user_id}", limit=rule[0], window_seconds=rule[1])


# ---------------------------------------------------------------------------
# Dating profile
# ---------------------------------------------------------------------------

async def ensure_dating_profile(user_id: str) -> dict:
    doc = await db.dating_profiles.find_one({"user_id": user_id})
    if doc:
        return doc
    profile = DatingProfile(user_id=user_id)
    await db.dating_profiles.update_one(
        {"user_id": user_id}, {"$setOnInsert": profile.to_mongo()}, upsert=True)
    return await db.dating_profiles.find_one({"user_id": user_id})


def owner_view(doc: dict) -> dict:
    return {
        "enabled": bool(doc.get("enabled")),
        "visibility": doc.get("visibility", "DATING_MEMBERS"),
        "intent": doc.get("intent"),
        "intent_label": config.DATING_INTENT_OPTIONS.get(doc.get("intent") or ""),
        "gender": doc.get("gender"),
        "show_gender": bool(doc.get("show_gender")),
        "interested_in": doc.get("interested_in") or [],
        "age_min": doc.get("age_min", 18),
        "age_max": doc.get("age_max", 99),
        "ideal_connection": doc.get("ideal_connection"),
        "relationship_preferences": doc.get("relationship_preferences") or [],
        "activities": doc.get("activities") or [],
        "conversation_starters": doc.get("conversation_starters") or [],
        "boundaries": doc.get("boundaries"),
        "updated_at": doc.get("updated_at"),
    }


async def get_profile(user_id: str) -> dict:
    doc = await ensure_dating_profile(user_id)
    base = await profile_service.raw_profile(user_id)
    return {**owner_view(doc), "age_confirmed": bool(base.get("birth_date")),
            "minimum_age": config.MINIMUM_AGE}


async def update_profile(user_id: str, payload, ip: str | None = None) -> dict:
    await ensure_dating_profile(user_id)
    updates: dict = {}
    if payload.intent is not None:
        if payload.intent and payload.intent not in config.DATING_INTENT_OPTIONS:
            raise invalid_request("Choose what you're here for.")
        updates["intent"] = payload.intent or None
    if payload.visibility is not None:
        if payload.visibility not in config.DATING_VISIBILITY_OPTIONS:
            raise invalid_request("Choose a valid dating profile visibility.")
        updates["visibility"] = payload.visibility
    if payload.gender is not None:
        if payload.gender and payload.gender not in config.DATING_GENDER_OPTIONS:
            raise invalid_request("Choose a valid option.")
        updates["gender"] = payload.gender or None
    if payload.show_gender is not None:
        updates["show_gender"] = bool(payload.show_gender)
    if payload.interested_in is not None:
        updates["interested_in"] = [x for x in payload.interested_in
                                    if x in config.DATING_INTERESTED_IN_OPTIONS][:3]
    if payload.age_min is not None:
        updates["age_min"] = max(config.MINIMUM_AGE, payload.age_min)
    if payload.age_max is not None:
        updates["age_max"] = min(config.MAXIMUM_AGE, payload.age_max)
    for field in ("ideal_connection", "boundaries"):
        value = getattr(payload, field)
        if value is not None:
            updates[field] = profile_service.clean_text(value, config.PEOPLE_TEXT_MAX_LENGTH)
    if payload.relationship_preferences is not None:
        updates["relationship_preferences"] = profile_service.clean_list(
            payload.relationship_preferences, config.RELATIONSHIP_PREFERENCE_OPTIONS, 6)
    if payload.activities is not None:
        updates["activities"] = profile_service.clean_list(payload.activities, None, 8, 40)
    if payload.conversation_starters is not None:
        updates["conversation_starters"] = profile_service.clean_list(
            payload.conversation_starters, None, config.DATING_STARTERS_MAX, 140)

    current = await db.dating_profiles.find_one({"user_id": user_id})
    age_min = updates.get("age_min", current.get("age_min", 18))
    age_max = updates.get("age_max", current.get("age_max", 99))
    if age_min > age_max:
        raise invalid_request("The minimum age must be lower than the maximum age.")

    if payload.enabled is not None:
        if payload.enabled:
            base = await profile_service.raw_profile(user_id)
            age = profile_service.age_from(base.get("birth_date"))
            if age is None:
                raise invalid_request("Add your date of birth before turning on dating.")
            if age < config.MINIMUM_AGE:
                raise invalid_request("Dating on Alexanders.life is for adults only.")
            if not (updates.get("intent") or current.get("intent")):
                raise invalid_request("Tell people what you're here for first.")
            if not (updates.get("interested_in") or current.get("interested_in")):
                raise invalid_request("Choose who you'd like to meet before turning on dating.")
        updates["enabled"] = bool(payload.enabled)

    if updates:
        updates["updated_at"] = utcnow_iso()
        await db.dating_profiles.update_one({"user_id": user_id}, {"$set": updates})
        # Keep the social "looking for" signal consistent with an explicit opt-in.
        if updates.get("enabled") is True:
            await db.citizen_profiles.update_one(
                {"user_id": user_id}, {"$addToSet": {"looking_for": "DATING"}})
        await audit_service.record(
            audit_service.SOCIAL_PROFILE_UPDATED, actor_user_id=user_id,
            metadata={"dating_fields": [k for k in updates if k != "updated_at"]}, ip=ip)
    return await get_profile(user_id)


async def visible_dating(target_user_id: str, viewer_user_id: str | None) -> dict | None:
    """A dating profile is only shown to adults who opted in themselves."""
    if not viewer_user_id or not config.FEATURE_FLAGS.get("DATING_ENABLED"):
        return None
    target = await db.dating_profiles.find_one({"user_id": target_user_id})
    if not target or not target.get("enabled") or not target.get("intent"):
        return None
    base = await profile_service.raw_profile(target_user_id)
    age = profile_service.age_from(base.get("birth_date"))
    if age is None or age < config.MINIMUM_AGE:
        return None
    if viewer_user_id == target_user_id:
        return owner_view(target)
    visibility = target.get("visibility", "DATING_MEMBERS")
    if visibility == "HIDDEN":
        return None
    viewer = await db.dating_profiles.find_one({"user_id": viewer_user_id}, {"enabled": 1})
    connected = await social_service.are_connected(viewer_user_id, target_user_id)
    if visibility == "CONNECTIONS" and not connected:
        return None
    if visibility == "DATING_MEMBERS" and not (viewer or {}).get("enabled") and not connected:
        return None
    return {
        "intent": target.get("intent"),
        "intent_label": config.DATING_INTENT_OPTIONS.get(target.get("intent") or ""),
        "gender": target.get("gender") if target.get("show_gender") else None,
        "ideal_connection": target.get("ideal_connection"),
        "relationship_preferences": target.get("relationship_preferences") or [],
        "activities": target.get("activities") or [],
        "conversation_starters": target.get("conversation_starters") or [],
        "boundaries": target.get("boundaries"),
    }


# ---------------------------------------------------------------------------
# Interest, matches and passes
# ---------------------------------------------------------------------------

async def has_interest(actor_user_id: str, target_user_id: str) -> bool:
    return bool(await db.relationships.find_one(
        {"kind": RelationshipKind.INTEREST.value, "actor_user_id": actor_user_id,
         "target_user_id": target_user_id, "status": RelationshipStatus.ACTIVE.value},
        {"_id": 1}))


async def is_matched(user_a: str, user_b: str) -> bool:
    return await has_interest(user_a, user_b) and await has_interest(user_b, user_a)


async def dating_state(viewer_user_id: str, target_user_id: str) -> dict:
    """Viewer-safe: never reveals one-way interest from the other person."""
    if viewer_user_id == target_user_id:
        return {"interested": False, "matched": False}
    mine = await has_interest(viewer_user_id, target_user_id)
    matched = mine and await has_interest(target_user_id, viewer_user_id)
    return {"interested": mine, "matched": matched}


async def _set_relationship(kind: str, actor: str, target: str, active: bool):
    now = utcnow_iso()
    from ..models import new_id
    await db.relationships.update_one(
        {"kind": kind, "actor_user_id": actor, "target_user_id": target},
        {"$setOnInsert": {"_id": new_id(), "created_at": now},
         "$set": {"status": RelationshipStatus.ACTIVE.value if active
                  else RelationshipStatus.REMOVED.value,
                  "ended_at": None if active else now, "updated_at": now}},
        upsert=True,
    )


async def express_interest(viewer_user_id: str, alexander_id: str, ip: str | None = None) -> dict:
    identity = await social_service.resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    if target_user_id == viewer_user_id:
        raise self_interaction()
    await social_service.require_interactable(viewer_user_id, target_user_id)
    if await social_service.is_demo_user(target_user_id):
        raise interaction_not_allowed()
    _limit("interest", viewer_user_id)

    from . import citizen_service
    settings = await citizen_service.read_settings(target_user_id)
    if not await citizen_service.is_discoverable(target_user_id, viewer_user_id, settings) and \
            not await social_service.are_connected(viewer_user_id, target_user_id):
        raise interaction_not_allowed()

    # Dating-profile interest needs both people to have opted in.
    viewer_dating = await db.dating_profiles.find_one({"user_id": viewer_user_id}, {"enabled": 1})
    if not (viewer_dating or {}).get("enabled"):
        raise invalid_request("Turn on your dating profile to show interest.")
    if not await visible_dating(target_user_id, viewer_user_id):
        raise interaction_not_allowed()

    already = await has_interest(viewer_user_id, target_user_id)
    await _set_relationship(RelationshipKind.INTEREST.value, viewer_user_id, target_user_id, True)
    await _set_relationship(RelationshipKind.PASS.value, viewer_user_id, target_user_id, False)
    matched = await has_interest(target_user_id, viewer_user_id)
    viewer_alexander_id = await social_service.alexander_id_of(viewer_user_id)

    if not already:
        if matched:
            for recipient, actor, other_id in (
                    (target_user_id, viewer_user_id, viewer_alexander_id),
                    (viewer_user_id, target_user_id, alexander_id)):
                await notification_service.create(
                    recipient_user_id=recipient,
                    notification_type=NotificationType.MATCHED.value,
                    actor_user_id=actor, target_type="CITIZEN", target_id=other_id,
                    message=f"You matched with {other_id}. Start a conversation.",
                    event_key=f"MATCHED:{recipient}:{actor}", refresh=True,
                    metadata={"alexander_id": other_id},
                )
        else:
            # Anonymous by design: the other person only learns on a match.
            await notification_service.create(
                recipient_user_id=target_user_id,
                notification_type=NotificationType.PROFILE_LIKED.value,
                actor_user_id=None, target_type="DATING", target_id=None,
                message="Someone liked your profile. Keep exploring — it could be a match.",
                event_key=f"PROFILE_LIKED:{target_user_id}:{viewer_user_id}", refresh=True,
            )
        await audit_service.record(
            "DATING_INTEREST", actor_user_id=viewer_user_id, target_user_id=target_user_id,
            metadata={"matched": matched}, ip=ip)
    return {"alexander_id": alexander_id, "interested": True, "matched": matched}


async def withdraw_interest(viewer_user_id: str, alexander_id: str, ip: str | None = None) -> dict:
    identity = await social_service.resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    await _set_relationship(RelationshipKind.INTEREST.value, viewer_user_id, target_user_id, False)
    await audit_service.record("DATING_INTEREST_WITHDRAWN", actor_user_id=viewer_user_id,
                               target_user_id=target_user_id, ip=ip)
    return {"alexander_id": alexander_id, "interested": False, "matched": False}


async def pass_person(viewer_user_id: str, alexander_id: str) -> dict:
    identity = await social_service.resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    if target_user_id == viewer_user_id:
        raise self_interaction()
    await _set_relationship(RelationshipKind.PASS.value, viewer_user_id, target_user_id, True)
    return {"alexander_id": alexander_id, "passed": True}


async def undo_pass(viewer_user_id: str, alexander_id: str) -> dict:
    identity = await social_service.resolve_citizen(alexander_id)
    await _set_relationship(RelationshipKind.PASS.value, viewer_user_id, identity["user_id"], False)
    return {"alexander_id": alexander_id, "passed": False}


async def passed_ids(user_id: str) -> set[str]:
    docs = await db.relationships.find(
        {"kind": RelationshipKind.PASS.value, "actor_user_id": user_id,
         "status": RelationshipStatus.ACTIVE.value}, {"target_user_id": 1}).to_list(2000)
    return {d["target_user_id"] for d in docs}


async def match_ids(user_id: str) -> list[str]:
    mine = await db.relationships.find(
        {"kind": RelationshipKind.INTEREST.value, "actor_user_id": user_id,
         "status": RelationshipStatus.ACTIVE.value}, {"target_user_id": 1, "updated_at": 1}
    ).sort("updated_at", -1).to_list(2000)
    targets = [d["target_user_id"] for d in mine]
    if not targets:
        return []
    back = await db.relationships.find(
        {"kind": RelationshipKind.INTEREST.value, "actor_user_id": {"$in": targets},
         "target_user_id": user_id, "status": RelationshipStatus.ACTIVE.value},
        {"actor_user_id": 1}).to_list(2000)
    mutual = {d["actor_user_id"] for d in back}
    blocked = await social_service.blocked_user_ids(user_id)
    return [t for t in targets if t in mutual and t not in blocked]


async def matches(user_id: str, limit: int = 50) -> dict:
    from . import discovery_service
    ids = (await match_ids(user_id))[:limit]
    items = await discovery_service.cards_for_ids(ids, user_id, mode="DATE")
    received = await db.relationships.count_documents(
        {"kind": RelationshipKind.INTEREST.value, "target_user_id": user_id,
         "status": RelationshipStatus.ACTIVE.value})
    sent = await db.relationships.count_documents(
        {"kind": RelationshipKind.INTEREST.value, "actor_user_id": user_id,
         "status": RelationshipStatus.ACTIVE.value})
    return {"items": items, "total": len(items),
            "interest_received": max(0, received - len(ids)), "interest_sent": sent}
