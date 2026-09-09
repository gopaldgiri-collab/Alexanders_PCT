"""Career, skills, XP progression, achievements and leaderboards.

All progression is server-authoritative: XP, levels, reputation, earnings and
achievements are derived from real records. A client can never submit them.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import learning_already_completed, skill_not_found
from ..models import (
    CareerProfile, CitizenAchievement, CitizenSkill, LearningCompletion, NotificationType,
    utcnow_iso,
)
from . import audit_service

logger = logging.getLogger("alexander.career")

SKILL_LOOKUP = {
    code: category
    for category, codes in config.SKILL_CATEGORIES.items()
    for code in codes
}
LEARNING_LOOKUP = {a["code"]: a for a in config.LEARNING_ACTIVITIES}


def skill_label(code: str) -> str:
    return code.replace("_", " ").title()


def level_for_xp(xp: int) -> int:
    level = 1
    for index, threshold in enumerate(config.SKILL_LEVEL_XP):
        if xp >= threshold:
            level = index + 1
    return min(level, config.SKILL_MAX_LEVEL)


def level_progress(xp: int) -> dict:
    level = level_for_xp(xp)
    floor = config.SKILL_LEVEL_XP[level - 1]
    ceiling = config.SKILL_LEVEL_XP[level] if level < config.SKILL_MAX_LEVEL else None
    span = (ceiling - floor) if ceiling else 1
    percent = 100 if ceiling is None else max(0, min(100, round(((xp - floor) / span) * 100)))
    return {
        "level": level,
        "level_name": config.SKILL_LEVEL_NAMES[level - 1],
        "xp": xp,
        "xp_into_level": xp - floor,
        "xp_for_next_level": ceiling,
        "percent": percent,
        "max_level": config.SKILL_MAX_LEVEL,
    }


async def ensure_career(user_id: str) -> CareerProfile:
    doc = await db.career_profiles.find_one({"user_id": user_id})
    if doc:
        return CareerProfile.from_mongo(doc)
    profile = CareerProfile(user_id=user_id)
    try:
        await db.career_profiles.insert_one(profile.to_mongo())
    except DuplicateKeyError:
        profile = CareerProfile.from_mongo(await db.career_profiles.find_one({"user_id": user_id}))
    return profile


async def read_career(user_id: str) -> CareerProfile:
    doc = await db.career_profiles.find_one({"user_id": user_id})
    return CareerProfile.from_mongo(doc) if doc else CareerProfile(user_id=user_id)


async def add_xp(user_id: str, amount: int, *, skill_codes: list[str] | None = None,
                 reason: str = "ACTIVITY") -> dict:
    """Applies XP to the career and, optionally, to specific skills."""
    amount = max(0, int(amount))
    if not amount:
        return {"xp_awarded": 0, "level_ups": []}
    await ensure_career(user_id)
    now = utcnow_iso()
    career = await db.career_profiles.find_one_and_update(
        {"user_id": user_id},
        {"$inc": {"total_xp": amount}, "$set": {"updated_at": now}},
        return_document=True,
    )
    career_level = max(1, 1 + int(career.get("total_xp", 0)) // config.CAREER_LEVEL_XP_STEP)
    if career_level != career.get("career_level"):
        await db.career_profiles.update_one(
            {"user_id": user_id}, {"$set": {"career_level": career_level, "updated_at": now}}
        )

    level_ups = []
    for code in dict.fromkeys(skill_codes or []):
        if code not in SKILL_LOOKUP:
            continue
        skill = CitizenSkill(user_id=user_id, skill_code=code, category=SKILL_LOOKUP[code])
        updated = await db.citizen_skills.find_one_and_update(
            {"user_id": user_id, "skill_code": code},
            {"$inc": {"xp": amount},
             "$setOnInsert": {"_id": skill.id, "category": SKILL_LOOKUP[code],
                              "created_at": now},
             "$set": {"updated_at": now}},
            upsert=True, return_document=True,
        )
        new_level = level_for_xp(int(updated.get("xp", 0)))
        if new_level != updated.get("level", 1):
            await db.citizen_skills.update_one(
                {"_id": updated["_id"]}, {"$set": {"level": new_level, "updated_at": now}}
            )
            level_ups.append({"skill_code": code, "level": new_level})
            await audit_service.record(
                audit_service.SKILL_LEVEL_UP, actor_user_id=user_id,
                metadata={"skill_code": code, "level": new_level},
            )
            await _notify(
                user_id, NotificationType.SYSTEM.value,
                f"You reached {config.SKILL_LEVEL_NAMES[new_level - 1]} in {skill_label(code)}.",
                event_key=f"SKILL_LEVEL:{user_id}:{code}:{new_level}",
            )
            await _activity(user_id, "SKILL_LEVEL_REACHED",
                            f"Reached {config.SKILL_LEVEL_NAMES[new_level - 1]} in "
                            f"{skill_label(code)}",
                            metadata={"skill_code": code, "level": new_level})
    await sync_achievements(user_id)
    return {"xp_awarded": amount, "career_level": career_level, "level_ups": level_ups,
            "reason": reason}


async def _notify(user_id: str, notification_type: str, message: str, *, event_key: str):
    try:
        from . import notification_service
        await notification_service.create(
            recipient_user_id=user_id, notification_type=notification_type,
            message=message, event_key=event_key, target_type="CAREER",
        )
    except Exception:  # pragma: no cover
        pass


async def _activity(user_id: str, event_type: str, message: str, metadata: dict | None = None):
    try:
        from . import activity_service
        await activity_service.record(user_id, event_type, message=message,
                                      metadata=metadata or {}, visibility="PUBLIC")
    except Exception:  # pragma: no cover
        pass


async def skills_for(user_id: str) -> list[dict]:
    docs = await db.citizen_skills.find({"user_id": user_id}).sort("xp", -1).to_list(100)
    return [
        {"skill_code": d["skill_code"], "label": skill_label(d["skill_code"]),
         "category": d.get("category"), **level_progress(int(d.get("xp", 0)))}
        for d in docs
    ]


def skill_catalogue() -> list[dict]:
    return [
        {"category": category,
         "skills": [{"skill_code": code, "label": skill_label(code)} for code in codes]}
        for category, codes in config.SKILL_CATEGORIES.items()
    ]


async def reputation(user_id: str) -> dict:
    career = await read_career(user_id)
    count = career.rating_count or 0
    average = round(career.rating_total / count, 2) if count else None
    return {
        "rating": average,
        "reviews": count,
        "completed": career.work_completed,
        "cancelled": career.work_cancelled,
        "score": round((average or 0) * 20) if average else 0,
    }


async def complete_learning(user_id: str, activity_code: str) -> dict:
    activity = LEARNING_LOOKUP.get(activity_code)
    if not activity:
        raise skill_not_found()
    completion = LearningCompletion(
        user_id=user_id, activity_code=activity_code, skill_code=activity["skill"],
        xp=activity["xp"],
    )
    try:
        await db.learning_completions.insert_one(completion.to_mongo())
    except DuplicateKeyError:
        raise learning_already_completed()
    progression = await add_xp(user_id, activity["xp"], skill_codes=[activity["skill"]],
                               reason="LEARNING")
    await audit_service.record(
        audit_service.LEARNING_COMPLETED, actor_user_id=user_id,
        metadata={"activity_code": activity_code, "xp": activity["xp"]},
    )
    return {"activity": activity, "progression": progression}


async def learning_catalogue(user_id: str) -> list[dict]:
    completed = set(await db.learning_completions.distinct("activity_code", {"user_id": user_id}))
    return [
        {**activity, "label": skill_label(activity["skill"]),
         "completed": activity["code"] in completed}
        for activity in config.LEARNING_ACTIVITIES
    ]


# ---------------------------------------------------------------------------
# Achievements (derived from real activity, awarded server-side only)
# ---------------------------------------------------------------------------

async def _achievement_rules(user_id: str) -> dict[str, dict]:
    earned: dict[str, dict] = {}
    career = await read_career(user_id)

    if career.work_completed > 0:
        earned["FIRST_JOB"] = {"completed": career.work_completed}
    if int(career.lifetime_earnings or 0) >= config.ACHIEVEMENT_FIRST_MILLION_ALEX:
        earned["FIRST_MILLION"] = {"earnings": career.lifetime_earnings}
    if career.products_published > 0:
        earned["CREATOR"] = {"products": career.products_published}
    if await db.work_listings.count_documents({"employer_user_id": user_id}) > 0:
        earned["ENTREPRENEUR"] = {}
    if await db.citizen_skills.count_documents(
            {"user_id": user_id, "level": {"$gte": config.SKILL_MAX_LEVEL}}) > 0:
        earned["SKILL_MASTER"] = {}
    cities = await db.work_orders.distinct(
        "city_id", {"worker_user_id": user_id, "status": "COMPLETED", "city_id": {"$ne": None}}
    )
    if len(cities) >= config.ACHIEVEMENT_GLOBAL_CITIZEN_CITIES:
        earned["GLOBAL_CITIZEN"] = {"cities": len(cities)}
    return earned


async def sync_achievements(user_id: str) -> list[str]:
    try:
        earned = await _achievement_rules(user_id)
        existing = set(await db.citizen_achievements.distinct(
            "achievement_code", {"user_id": user_id}))
        awarded = []
        for code, metadata in earned.items():
            if code in existing or code not in config.ACHIEVEMENT_DEFINITIONS:
                continue
            record = CitizenAchievement(user_id=user_id, achievement_code=code,
                                        metadata=metadata)
            try:
                await db.citizen_achievements.insert_one(record.to_mongo())
            except DuplicateKeyError:
                continue
            awarded.append(code)
            definition = config.ACHIEVEMENT_DEFINITIONS[code]
            await audit_service.record(
                audit_service.ACHIEVEMENT_UNLOCKED, actor_user_id=user_id,
                metadata={"achievement_code": code},
            )
            await _notify(user_id, NotificationType.SYSTEM.value,
                          f"Achievement unlocked: {definition['label']}.",
                          event_key=f"ACHIEVEMENT:{user_id}:{code}")
        return awarded
    except Exception as exc:  # pragma: no cover - achievements never break a flow
        logger.warning("Achievement sync failed for %s: %s", user_id, exc)
        return []


async def achievements_for(user_id: str) -> list[dict]:
    docs = await db.citizen_achievements.find({"user_id": user_id}) \
        .sort("awarded_at", 1).to_list(50)
    unlocked = {d["achievement_code"]: d for d in docs}
    return [
        {"achievement_code": code, "label": definition["label"],
         "description": definition["description"],
         "unlocked": code in unlocked,
         "awarded_at": (unlocked.get(code) or {}).get("awarded_at")}
        for code, definition in config.ACHIEVEMENT_DEFINITIONS.items()
    ]


# ---------------------------------------------------------------------------
# Career views
# ---------------------------------------------------------------------------

async def my_career(user_id: str) -> dict:
    career = await ensure_career(user_id)
    await sync_achievements(user_id)
    career = await read_career(user_id)
    return {
        "title": career.title,
        "career_level": career.career_level,
        "total_xp": career.total_xp,
        "next_level_xp": (career.career_level) * config.CAREER_LEVEL_XP_STEP,
        "work_completed": career.work_completed,
        "work_cancelled": career.work_cancelled,
        "lifetime_earnings": career.lifetime_earnings,
        "creator_earnings": career.creator_earnings,
        "products_published": career.products_published,
        "reputation": await reputation(user_id),
        "skills": await skills_for(user_id),
        "achievements": await achievements_for(user_id),
        "privacy": {
            "show_career": career.show_career,
            "show_skills": career.show_skills,
            "show_work_history": career.show_work_history,
            "show_products": career.show_products,
            "show_earnings": career.show_earnings,
            "show_on_leaderboard": career.show_on_leaderboard,
        },
        "title_max_length": config.CAREER_TITLE_MAX_LENGTH,
        "disclaimer": config.WORK_DISCLAIMER,
    }


async def public_career(target_user_id: str, viewer_user_id: str | None,
                        profile_visibility: str) -> dict | None:
    """Career block for a public citizen profile. Phase 5 privacy stays in charge."""
    career = await read_career(target_user_id)
    is_self = viewer_user_id == target_user_id
    if not is_self and (not career.show_career or profile_visibility != "PUBLIC"):
        return None
    view = {
        "title": career.title,
        "career_level": career.career_level,
        "total_xp": career.total_xp,
        "work_completed": career.work_completed,
        "reputation": await reputation(target_user_id),
        "skills": await skills_for(target_user_id) if (career.show_skills or is_self) else [],
        "achievements": [a for a in await achievements_for(target_user_id) if a["unlocked"]],
        "products_published": career.products_published if (career.show_products or is_self) else None,
    }
    if career.show_earnings or is_self:
        view["lifetime_earnings"] = career.lifetime_earnings
        view["creator_earnings"] = career.creator_earnings
    return view


async def update_career(user_id: str, payload, ip: str | None = None) -> dict:
    await ensure_career(user_id)
    updates: dict = {"updated_at": utcnow_iso()}
    if payload.title is not None:
        cleaned = " ".join(str(payload.title).split())[:config.CAREER_TITLE_MAX_LENGTH]
        updates["title"] = cleaned or None
    for field in ("show_career", "show_skills", "show_work_history", "show_products",
                  "show_earnings", "show_on_leaderboard"):
        value = getattr(payload, field, None)
        if value is not None:
            updates[field] = bool(value)
    await db.career_profiles.update_one({"user_id": user_id}, {"$set": updates})
    await audit_service.record(
        audit_service.CAREER_UPDATED, actor_user_id=user_id,
        metadata={"fields": [k for k in updates if k != "updated_at"]}, ip=ip,
    )
    return await my_career(user_id)


async def record_earning(user_id: str, amount: int, *, creator: bool = False):
    """Mirrors settled earnings for display. The ledger stays authoritative."""
    await ensure_career(user_id)
    career = await read_career(user_id)
    updates = {"lifetime_earnings": str(int(career.lifetime_earnings or 0) + int(amount)),
               "updated_at": utcnow_iso()}
    if creator:
        updates["creator_earnings"] = str(int(career.creator_earnings or 0) + int(amount))
    await db.career_profiles.update_one({"user_id": user_id}, {"$set": updates})


# ---------------------------------------------------------------------------
# Leaderboards (optional, privacy respecting)
# ---------------------------------------------------------------------------

async def leaderboards(viewer_user_id: str) -> dict:
    if not config.FEATURE_FLAGS.get("LEADERBOARDS_ENABLED"):
        return {"enabled": False, "boards": {}}
    from . import social_service

    blocked = await social_service.blocked_user_ids(viewer_user_id)

    async def board(sort_field: str, label_field: str, extra_query: dict | None = None,
                    collection=None, group: dict | None = None) -> list[dict]:
        entries: list[dict] = []
        if group:
            pipeline = [{"$match": extra_query or {}}, group, {"$sort": {"value": -1}},
                        {"$limit": config.LEADERBOARD_SIZE * 3}]
            rows = [row async for row in collection.aggregate(pipeline)]
            candidates = [(row["_id"], row["value"]) for row in rows]
        else:
            query = {"show_on_leaderboard": {"$ne": False}}
            query.update(extra_query or {})
            docs = await db.career_profiles.find(query).sort(sort_field, -1) \
                .to_list(config.LEADERBOARD_SIZE * 3)
            if label_field in ("lifetime_earnings", "creator_earnings"):
                # ALEX amounts are exact integer strings, so sort numerically.
                docs.sort(key=lambda d: int(d.get(label_field) or 0), reverse=True)
            candidates = [(d["user_id"], d.get(label_field)) for d in docs]

        for user_id, value in candidates:
            if user_id in blocked:
                continue
            career = await read_career(user_id)
            if not career.show_on_leaderboard and user_id != viewer_user_id:
                continue
            identity = await db.alexander_identities.find_one(
                {"user_id": user_id}, {"alexander_id": 1})
            if not identity:
                continue
            entries.append({
                "alexander_id": identity["alexander_id"],
                "title": career.title,
                "value": str(value) if value is not None else "0",
                "is_self": user_id == viewer_user_id,
            })
            if len(entries) >= config.LEADERBOARD_SIZE:
                break
        return entries

    boards = {
        "top_experience": await board("total_xp", "total_xp"),
        "top_reputation": await board("rating_total", "work_completed",
                                      {"rating_count": {"$gt": 0}}),
        "top_creators": await board("products_published", "products_published",
                                    {"products_published": {"$gt": 0}}),
    }
    # Earnings only appear for citizens who explicitly made them visible.
    boards["top_earners"] = await board(
        "lifetime_earnings", "lifetime_earnings", {"show_earnings": True}
    )
    return {"enabled": True, "boards": boards, "disclaimer": config.WORK_DISCLAIMER}
