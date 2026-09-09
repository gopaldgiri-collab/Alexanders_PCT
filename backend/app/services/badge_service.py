"""Profile badges. Derived server-side from Phase 1-4 data only.

Clients can never create, modify or award a badge. Badges are additive: once a
citizen has earned one it stays part of their digital history.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..models import ActivityType, CitizenBadge, NotificationType
from . import audit_service

logger = logging.getLogger("alexander.badges")


async def _earned_rules(user_id: str) -> dict[str, dict]:
    """Evaluates every badge rule against the authoritative systems."""
    earned: dict[str, dict] = {}

    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"created_at": 1})
    if identity:
        earlier = await db.alexander_identities.count_documents(
            {"created_at": {"$lt": identity.get("created_at", "")}}
        )
        if earlier < config.EARLY_CITIZEN_MAX_CITIZENS:
            earned["EARLY_CITIZEN"] = {"citizen_number": earlier + 1}

    world = await db.citizen_world.find_one({"user_id": user_id}, {"home_asset_id": 1})
    if world and world.get("home_asset_id"):
        earned["FIRST_HOME"] = {}

    property_count = await db.assets.count_documents(
        {"owner_user_id": user_id, "category": "PROPERTY"}
    )
    if property_count > 0:
        earned["PROPERTY_OWNER"] = {"properties": property_count}

    cities_visited = await db.visits.count_documents({"user_id": user_id})
    if cities_visited >= config.WORLD_EXPLORER_MIN_CITIES:
        earned["WORLD_EXPLORER"] = {"cities_visited": cities_visited}

    categories = await db.assets.distinct("category", {"owner_user_id": user_id})
    if len(categories) >= config.COLLECTOR_MIN_CATEGORIES:
        earned["COLLECTOR"] = {"asset_types": len(categories)}

    return earned


async def sync(user_id: str) -> list[str]:
    """Awards any newly-earned badges. Idempotent and safe to call often."""
    try:
        earned = await _earned_rules(user_id)
        existing = set(await db.citizen_badges.distinct("badge_code", {"user_id": user_id}))
        awarded: list[str] = []
        for code, metadata in earned.items():
            if code in existing or code not in config.BADGE_DEFINITIONS:
                continue
            badge = CitizenBadge(user_id=user_id, badge_code=code, metadata=metadata)
            try:
                await db.citizen_badges.insert_one(badge.to_mongo())
            except DuplicateKeyError:
                continue
            awarded.append(code)
            definition = config.BADGE_DEFINITIONS[code]
            await audit_service.record(
                audit_service.BADGE_AWARDED, actor_user_id=user_id,
                metadata={"badge_code": code},
            )
            from . import activity_service, notification_service
            await notification_service.create(
                recipient_user_id=user_id,
                notification_type=NotificationType.BADGE_EARNED.value,
                target_type="BADGE", target_id=code,
                message=f"You earned the {definition['label']} badge.",
                event_key=f"BADGE:{user_id}:{code}",
            )
            await activity_service.record(
                user_id, ActivityType.BADGE_EARNED.value,
                target_type="BADGE", target_id=code,
                message=f"Earned the {definition['label']} badge",
                metadata={"badge_code": code}, once=True,
            )
        return awarded
    except Exception as exc:  # badges must never break a core workflow
        logger.warning("Badge sync failed for %s: %s", user_id, exc)
        return []


def definition_view(code: str, metadata: dict | None = None) -> dict:
    definition = config.BADGE_DEFINITIONS.get(code, {})
    return {
        "badge_code": code,
        "label": definition.get("label", code.replace("_", " ").title()),
        "description": definition.get("description"),
        "metadata": metadata or {},
    }


async def badges_for(user_id: str) -> list[dict]:
    docs = await db.citizen_badges.find({"user_id": user_id}).sort("awarded_at", 1).to_list(50)
    return [
        {**definition_view(d["badge_code"], d.get("metadata")), "awarded_at": d.get("awarded_at")}
        for d in docs
        if d["badge_code"] in config.BADGE_DEFINITIONS
    ]


async def badge_codes(user_id: str) -> list[str]:
    return [c for c in await db.citizen_badges.distinct("badge_code", {"user_id": user_id})
            if c in config.BADGE_DEFINITIONS]
