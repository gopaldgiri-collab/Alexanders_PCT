"""Phase 7 — Alexander digital businesses, entrepreneurship and organizations.

This service is the business-domain orchestration layer. It owns no money, no
identity, no geography and no social graph of its own:

    ALEX            -> Phase 2 economy_service (wallets / transactions / ledger)
    identity        -> Phase 1 alexander_identities
    headquarters    -> Phase 4 countries / cities / districts / buildings
    followers       -> Phase 5 relationships (kind BUSINESS_FOLLOW)
    messages        -> Phase 5 messaging_service
    reports         -> Phase 5 report_service
    jobs            -> Phase 6 work_listings / work_service
    products        -> Phase 6 digital_products / product_service
    citizen XP      -> Phase 6 career_service

Reputation, level, XP, statistics and the estimated business value are always
derived server-side. No endpoint anywhere accepts them from a client.
"""
import logging
import re

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    business_forbidden, business_has_open_escrow, business_invalid_state, business_limit_reached,
    business_name_not_allowed, business_name_taken, business_not_found, invalid_request,
)
from ..models import (
    Business, BusinessAchievement, BusinessEvent, BusinessEventType, BusinessMemberStatus,
    BusinessStatus, BusinessVisibility, NotificationType, new_id, utcnow_iso,
)
from ..security import rate_limit
from . import audit_service, social_service

logger = logging.getLogger("alexander.business")

FOLLOW_KIND = "BUSINESS_FOLLOW"


# ---------------------------------------------------------------------------
# Guards and small helpers
# ---------------------------------------------------------------------------

def limit(action: str, user_id: str):
    rule = config.BUSINESS_RATE_LIMITS.get(action)
    if rule:
        rate_limit(f"business:{action}:{user_id}", limit=rule[0], window_seconds=rule[1])


def normalize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9 ]+", " ", (name or "").lower())
    return " ".join(cleaned.split())


def _clean(value: str | None, maximum: int) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(str(value).split())[:maximum].strip()
    return cleaned or None


def validate_name(name: str) -> tuple[str, str]:
    display = " ".join((name or "").split())
    if len(display) < config.BUSINESS_NAME_MIN_LENGTH:
        raise business_name_not_allowed("Choose a longer business name.")
    if len(display) > config.BUSINESS_NAME_MAX_LENGTH:
        raise business_name_not_allowed("That business name is too long.")
    if not re.fullmatch(r"[A-Za-z0-9 .,&'\-()]+", display):
        raise business_name_not_allowed("Use letters, numbers and simple punctuation only.")
    normalized = normalize_name(display)
    if not normalized:
        raise business_name_not_allowed()
    if normalized in config.BUSINESS_RESERVED_NAMES:
        raise business_name_not_allowed("That name is reserved in Alexander.")
    for term in config.BUSINESS_RESERVED_BRAND_TERMS:
        if term in normalized:
            raise business_name_not_allowed(
                "Real-world brand names cannot be claimed by a citizen business."
            )
    for term in config.BUSINESS_PROHIBITED_TERMS:
        if term in normalized:
            raise business_name_not_allowed(
                "That kind of business is not permitted in Alexander."
            )
    return display, normalized


def validate_definition(category: str, industry: str | None) -> tuple[str, str | None]:
    category = (category or "").upper()
    definition = config.BUSINESS_CATEGORIES.get(category)
    if not definition:
        raise invalid_request("Choose a valid business category.")
    if industry:
        industry = industry.upper()
        if industry not in definition["industries"]:
            raise invalid_request("Choose an industry that belongs to this category.")
    return category, industry


def role_definition(role: str) -> dict:
    return config.BUSINESS_ROLES.get((role or "").upper(), {})


def role_permissions(role: str) -> list[str]:
    return list(role_definition(role).get("permissions") or [])


def is_owner_role(role: str) -> bool:
    return bool(role_definition(role).get("owner"))


async def next_business_code() -> str:
    counter = await db.counters.find_one_and_update(
        {"name": "business"}, {"$inc": {"value": 1}}, upsert=True, return_document=True,
    )
    return f"{config.BUSINESS_CODE_PREFIX}-{counter['value']:06d}"


async def alexander_id_of(user_id: str) -> str | None:
    doc = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    return doc.get("alexander_id") if doc else None


async def get(business_id: str) -> dict | None:
    if not business_id:
        return None
    return await db.businesses.find_one({"_id": business_id})


async def require(business_id: str) -> dict:
    doc = await get(business_id)
    if not doc:
        raise business_not_found()
    return doc


async def member_record(business_id: str, user_id: str) -> dict | None:
    if not user_id:
        return None
    return await db.business_members.find_one({"business_id": business_id, "user_id": user_id})


def effective_permissions(member: dict | None) -> list[str]:
    if not member or member.get("status") != BusinessMemberStatus.ACTIVE.value:
        return []
    permissions = set(role_permissions(member.get("role", "")))
    for extra in member.get("permissions") or []:
        if extra in config.BUSINESS_PERMISSIONS:
            permissions.add(extra)
    return sorted(permissions)


async def require_permission(business_id: str, user_id: str, permission: str | None = None,
                             *, allow_statuses: list[str] | None = None) -> tuple[dict, dict]:
    """Server-side authorization: existence -> membership -> role -> status.

    Business ids, roles and permissions supplied by a client are never trusted.
    """
    business = await require(business_id)
    member = await member_record(business_id, user_id)
    if not member or member.get("status") != BusinessMemberStatus.ACTIVE.value:
        # Deliberately generic: never confirm private business membership.
        raise business_forbidden()
    if permission and permission not in effective_permissions(member):
        raise business_forbidden()
    statuses = allow_statuses if allow_statuses is not None else config.BUSINESS_STATUSES
    if business.get("status") not in statuses:
        raise business_invalid_state(
            f"This business is {str(business.get('status', '')).lower()}."
        )
    return business, member


def require_operating(business: dict):
    if business.get("status") not in config.BUSINESS_OPERATING_STATUSES:
        raise business_invalid_state(
            "Only an active business can create new activity in Alexander."
        )


async def owner_user_ids(business_id: str) -> list[str]:
    docs = await db.business_members.find(
        {"business_id": business_id, "status": BusinessMemberStatus.ACTIVE.value},
        {"user_id": 1, "role": 1},
    ).to_list(config.BUSINESS_MAX_MEMBERS)
    return [d["user_id"] for d in docs if is_owner_role(d.get("role", ""))]


# ---------------------------------------------------------------------------
# History, notifications and activity (existing infrastructure only)
# ---------------------------------------------------------------------------

async def record_event(business_id: str, event_type: str, *, actor_user_id: str | None = None,
                       target_user_id: str | None = None, message: str | None = None,
                       metadata: dict | None = None) -> BusinessEvent | None:
    """Append-only business history. Never raises into a business workflow."""
    try:
        event = BusinessEvent(
            business_id=business_id, event_type=event_type, actor_user_id=actor_user_id,
            target_user_id=target_user_id, message=message, metadata=metadata or {},
        )
        await db.business_events.insert_one(event.to_mongo())
        return event
    except Exception as exc:  # pragma: no cover
        logger.warning("Business event failed (%s): %s", event_type, exc)
        return None


async def notify(user_id: str | None, message: str, *, event_key: str, business_id: str,
                 actor_user_id: str | None = None):
    if not user_id:
        return
    try:
        from . import notification_service
        await notification_service.create(
            recipient_user_id=user_id, notification_type=NotificationType.SYSTEM.value,
            actor_user_id=actor_user_id, target_type="BUSINESS", target_id=business_id,
            message=message, event_key=event_key,
        )
    except Exception:  # pragma: no cover
        pass


async def notify_owners(business_id: str, message: str, *, event_key: str,
                        actor_user_id: str | None = None, skip_user_id: str | None = None):
    for user_id in await owner_user_ids(business_id):
        if user_id == skip_user_id:
            continue
        await notify(user_id, message, event_key=f"{event_key}:{user_id}",
                     business_id=business_id, actor_user_id=actor_user_id)


async def public_activity(business_id: str, actor_user_id: str, event_type: str, message: str,
                          metadata: dict | None = None):
    """Business milestones surface through the existing Phase 5 activity feed."""
    try:
        from . import activity_service
        await activity_service.record(
            actor_user_id, event_type, target_type="BUSINESS", target_id=business_id,
            message=message, metadata=metadata or {}, visibility="PUBLIC",
        )
    except Exception:  # pragma: no cover
        pass


# ---------------------------------------------------------------------------
# Server-derived progression: XP, level, reputation, valuation, achievements
# ---------------------------------------------------------------------------

def level_for_xp(xp: int) -> dict:
    current = config.BUSINESS_LEVELS[0]
    for tier in config.BUSINESS_LEVELS:
        if xp >= tier["min_xp"]:
            current = tier
    return current


def level_progress(xp: int) -> dict:
    tier = level_for_xp(xp)
    nxt = next((t for t in config.BUSINESS_LEVELS if t["min_xp"] > xp), None)
    span = (nxt["min_xp"] - tier["min_xp"]) if nxt else 0
    earned = xp - tier["min_xp"]
    return {
        "level": tier["level"],
        "label": tier["label"],
        "xp": xp,
        "next_level_xp": nxt["min_xp"] if nxt else None,
        "next_label": nxt["label"] if nxt else None,
        "percent": int(min(100, (earned * 100) // span)) if span else 100,
    }


async def add_xp(business_id: str, amount: int, *, reason: str = "ACTIVITY") -> dict:
    amount = max(0, int(amount))
    if not amount:
        return {"xp_awarded": 0}
    doc = await db.businesses.find_one_and_update(
        {"_id": business_id}, {"$inc": {"xp": amount}, "$set": {"updated_at": utcnow_iso()}},
        return_document=True,
    )
    if not doc:
        return {"xp_awarded": 0}
    tier = level_for_xp(int(doc.get("xp", 0)))
    if tier["level"] != int(doc.get("level", 1)):
        await db.businesses.update_one(
            {"_id": business_id},
            {"$set": {"level": tier["level"], "level_label": tier["label"],
                      "updated_at": utcnow_iso()}},
        )
        await record_event(business_id, BusinessEventType.LEVEL_UP.value,
                           message=f"Reached {tier['label']}",
                           metadata={"level": tier["level"], "reason": reason})
        await notify_owners(
            business_id, f"{doc.get('name')} reached {tier['label']}.",
            event_key=f"BUSINESS_LEVEL:{business_id}:{tier['level']}",
        )
        await public_activity(business_id, doc["founder_user_id"], "BUSINESS_LEVEL_UP",
                              f"{doc.get('name')} reached {tier['label']}",
                              {"level": tier["level"]})
    return {"xp_awarded": amount, "level": tier["level"]}


async def compute_reputation(business: dict) -> int:
    """Derived from real activity only — never submitted by a client."""
    score = config.BUSINESS_REPUTATION_BASE
    business_id = business["_id"]

    completed = int(business.get("work_completed_count", 0))
    score += min(20, completed * 2)

    review_count = int(business.get("review_count", 0))
    if review_count:
        average = int(business.get("review_total", 0)) / review_count
        score += max(-10, min(10, int(round((average - 3) * 5))))

    score += min(10, int(business.get("product_sales_count", 0)))

    payroll_runs = await db.business_payroll_runs.count_documents(
        {"business_id": business_id, "status": "COMPLETED"})
    payroll_partial = await db.business_payroll_runs.count_documents(
        {"business_id": business_id, "status": {"$in": ["PARTIAL", "FAILED"]}})
    if payroll_runs:
        score += 5
    score -= min(10, payroll_partial * 3)

    launched_at = business.get("launched_at") or business.get("created_at")
    score += min(5, _age_months(launched_at))

    score -= min(15, int(business.get("work_cancelled_count", 0)) * 3)

    upheld = await db.reports.count_documents(
        {"target_type": "BUSINESS", "target_id": business_id, "status": "RESOLVED"})
    score -= min(20, upheld * 5)

    return max(config.BUSINESS_REPUTATION_MIN, min(config.BUSINESS_REPUTATION_MAX, int(score)))


def _age_months(iso: str | None) -> int:
    if not iso:
        return 0
    from datetime import datetime, timezone
    try:
        started = datetime.fromisoformat(iso)
    except ValueError:
        return 0
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    delta = datetime.now(timezone.utc) - started
    return max(0, int(delta.days // 30))


def compute_valuation(business: dict, reputation: int) -> str:
    """"Alexander Estimated Business Value" — deterministic and fictional.

    This indicator never moves ALEX, is never real money and cannot be typed in
    by a founder.
    """
    capital = int(business.get("capital_contributed", "0") or 0)
    revenue = int(business.get("revenue_total", "0") or 0)
    base = (
        capital * config.BUSINESS_VALUATION_CAPITAL_WEIGHT
        + revenue * config.BUSINESS_VALUATION_REVENUE_MULTIPLE
        + int(business.get("employee_count", 0)) * config.BUSINESS_VALUATION_PER_EMPLOYEE
        + int(business.get("product_published_count", 0)) * config.BUSINESS_VALUATION_PER_PRODUCT
        + int(business.get("work_completed_count", 0))
        * config.BUSINESS_VALUATION_PER_COMPLETED_WORK
    )
    return str((base * (50 + int(reputation))) // 100)


async def refresh_metrics(business_id: str) -> dict:
    """Recomputes every derived statistic from its owning collection."""
    business = await get(business_id)
    if not business:
        return {}

    member_count = await db.business_members.count_documents(
        {"business_id": business_id, "status": BusinessMemberStatus.ACTIVE.value})
    employee_count = await db.business_members.count_documents(
        {"business_id": business_id, "status": BusinessMemberStatus.ACTIVE.value,
         "role": {"$nin": ["FOUNDER"]}})
    work_open = await db.work_listings.count_documents(
        {"employer_business_id": business_id, "status": {"$in": ["OPEN", "IN_PROGRESS",
                                                                 "SUBMITTED"]}})
    work_completed = await db.work_orders.count_documents(
        {"employer_business_id": business_id, "status": "COMPLETED"})
    work_cancelled = await db.work_orders.count_documents(
        {"employer_business_id": business_id, "status": "CANCELLED"})
    product_count = await db.digital_products.count_documents({"business_id": business_id})
    published = await db.digital_products.count_documents(
        {"business_id": business_id, "status": "PUBLISHED"})
    sales = await db.digital_product_orders.count_documents(
        {"business_id": business_id, "status": "COMPLETED"})
    followers = await db.relationships.count_documents(
        {"kind": FOLLOW_KIND, "target_user_id": business_id, "status": "ACTIVE"})

    updates = {
        "member_count": member_count,
        "employee_count": employee_count,
        "work_open_count": work_open,
        "work_completed_count": work_completed,
        "work_cancelled_count": work_cancelled,
        "product_count": product_count,
        "product_published_count": published,
        "product_sales_count": sales,
        "follower_count": followers,
        "updated_at": utcnow_iso(),
    }
    merged = {**business, **updates}
    reputation = await compute_reputation(merged)
    updates["reputation_score"] = reputation
    updates["reputation_computed_at"] = utcnow_iso()
    updates["estimated_value"] = compute_valuation(merged, reputation)
    tier = level_for_xp(int(business.get("xp", 0)))
    updates["level"] = tier["level"]
    updates["level_label"] = tier["label"]

    await db.businesses.update_one({"_id": business_id}, {"$set": updates})
    await sync_achievements(business_id)
    return updates


async def sync_achievements(business_id: str) -> list[str]:
    """Derived from real activity only. Clients can never unlock achievements."""
    if not config.FEATURE_FLAGS.get("BUSINESS_ACHIEVEMENTS_ENABLED"):
        return []
    business = await get(business_id)
    if not business:
        return []

    revenue = int(business.get("revenue_total", "0") or 0)
    review_count = int(business.get("review_count", 0))
    average = (int(business.get("review_total", 0)) / review_count) if review_count else 0
    rules = {
        "FIRST_BUSINESS": business.get("status") != BusinessStatus.DRAFT.value,
        "FIRST_EMPLOYEE": int(business.get("employee_count", 0)) >= 1,
        "FIRST_OPPORTUNITY": await db.work_listings.count_documents(
            {"employer_business_id": business_id}) >= 1,
        "FIRST_PRODUCT": int(business.get("product_published_count", 0)) >= 1,
        "FIRST_SALE": int(business.get("product_sales_count", 0)) >= 1,
        "FIRST_MILLION_REVENUE": revenue >= config.BUSINESS_ACHIEVEMENT_FIRST_MILLION_ALEX,
        "TEN_EMPLOYEES": int(business.get("employee_count", 0))
        >= config.BUSINESS_ACHIEVEMENT_EMPLOYEES,
        "HUNDRED_JOBS": int(business.get("work_completed_count", 0))
        >= config.BUSINESS_ACHIEVEMENT_JOBS,
        "TOP_EMPLOYER": int(business.get("work_completed_count", 0))
        >= config.BUSINESS_ACHIEVEMENT_TOP_EMPLOYER_JOBS and average >= 4,
        "HIGHLY_RATED": int(business.get("reputation_score", 0))
        >= config.BUSINESS_ACHIEVEMENT_REPUTATION,
        "GLOBAL_PRESENCE": len(business.get("engaged_city_ids") or [])
        >= config.BUSINESS_ACHIEVEMENT_CITIES,
        "DIGITAL_EMPIRE": int(business.get("level", 1)) >= config.BUSINESS_LEVELS[-1]["level"],
    }
    awarded: list[str] = []
    for code, met in rules.items():
        if not met or code not in config.BUSINESS_ACHIEVEMENT_DEFINITIONS:
            continue
        record = BusinessAchievement(business_id=business_id, achievement_code=code)
        try:
            await db.business_achievements.insert_one(record.to_mongo())
        except DuplicateKeyError:
            continue
        awarded.append(code)
        definition = config.BUSINESS_ACHIEVEMENT_DEFINITIONS[code]
        await record_event(business_id, BusinessEventType.ACHIEVEMENT_UNLOCKED.value,
                           message=definition["label"], metadata={"achievement_code": code})
        await notify_owners(
            business_id, f"{business.get('name')} unlocked {definition['label']}.",
            event_key=f"BUSINESS_ACHIEVEMENT:{business_id}:{code}",
        )
    return awarded


async def achievements_for(business_id: str) -> list[dict]:
    docs = await db.business_achievements.find({"business_id": business_id}).to_list(100)
    unlocked = {d["achievement_code"]: d for d in docs}
    return [
        {"achievement_code": code, "label": definition["label"],
         "description": definition["description"],
         "unlocked": code in unlocked,
         "awarded_at": (unlocked.get(code) or {}).get("awarded_at")}
        for code, definition in config.BUSINESS_ACHIEVEMENT_DEFINITIONS.items()
    ]


# ---------------------------------------------------------------------------
# Headquarters (existing Phase 4 world entities only)
# ---------------------------------------------------------------------------

async def resolve_headquarters(city_id: str | None, district_id: str | None = None,
                               building_id: str | None = None) -> dict:
    if not city_id:
        return {}
    city = await db.cities.find_one({"_id": city_id}, {"name": 1, "country_id": 1})
    if not city:
        raise invalid_request("Choose a city that exists in the Alexander world.")
    country = await db.countries.find_one({"_id": city.get("country_id")}, {"name": 1}) \
        if city.get("country_id") else None
    headquarters = {
        "city_id": city["_id"], "city_name": city.get("name"),
        "country_id": city.get("country_id"), "country_name": (country or {}).get("name"),
    }
    if district_id:
        district = await db.districts.find_one(
            {"_id": district_id, "city_id": city["_id"]}, {"name": 1})
        if not district:
            raise invalid_request("Choose a district inside your headquarters city.")
        headquarters["district_id"] = district["_id"]
        headquarters["district_name"] = district.get("name")
    if building_id:
        building = await db.buildings.find_one(
            {"_id": building_id, "city_id": city["_id"]}, {"name": 1})
        if not building:
            raise invalid_request("Choose a building inside your headquarters city.")
        headquarters["building_id"] = building["_id"]
        headquarters["building_name"] = building.get("name")
    return headquarters


async def note_engagement_city(business_id: str, city_id: str | None):
    if not city_id:
        return
    await db.businesses.update_one(
        {"_id": business_id}, {"$addToSet": {"engaged_city_ids": city_id}}
    )


# ---------------------------------------------------------------------------
# Creation and lifecycle
# ---------------------------------------------------------------------------

DEFAULT_SETTINGS = {
    "show_team": True,
    "show_finance_summary": False,
    "allow_contact": True,
    "allow_applications": True,
    "show_on_city_page": True,
}


async def create_business(user_id: str, payload, ip: str | None = None) -> dict:
    from . import business_treasury_service

    limit("BUSINESS_CREATE", user_id)
    active = await db.businesses.count_documents(
        {"founder_user_id": user_id, "status": {"$in": ["DRAFT", "ACTIVE", "PAUSED"]}})
    if active >= config.BUSINESS_MAX_PER_CITIZEN:
        raise business_limit_reached(config.BUSINESS_MAX_PER_CITIZEN)

    name, normalized = validate_name(payload.name)
    category, industry = validate_definition(payload.category, payload.industry)
    if await db.businesses.find_one({"name_normalized": normalized}, {"_id": 1}):
        raise business_name_taken()

    visibility = (payload.visibility or config.DEFAULT_BUSINESS_VISIBILITY).upper()
    if visibility not in config.BUSINESS_VISIBILITY_OPTIONS:
        visibility = config.DEFAULT_BUSINESS_VISIBILITY
    headquarters = await resolve_headquarters(payload.city_id, payload.district_id,
                                              payload.building_id)

    capital = 0
    if payload.initial_capital:
        capital = int(payload.initial_capital)
        if capital and (capital < config.BUSINESS_MIN_CAPITAL_ALEX
                        or capital > config.BUSINESS_MAX_CAPITAL_ALEX):
            raise invalid_request(
                f"Founding capital must be between {config.BUSINESS_MIN_CAPITAL_ALEX:,} and "
                f"{config.BUSINESS_MAX_CAPITAL_ALEX:,} ALEX."
            )

    business = Business(
        business_code=await next_business_code(),
        name=name,
        name_normalized=normalized,
        short_name=_clean(payload.short_name, config.BUSINESS_SHORT_NAME_MAX_LENGTH),
        tagline=_clean(payload.tagline, config.BUSINESS_TAGLINE_MAX_LENGTH),
        description=_clean(payload.description, config.BUSINESS_DESCRIPTION_MAX_LENGTH),
        story=_clean(payload.story, config.BUSINESS_STORY_MAX_LENGTH),
        category=category,
        industry=industry,
        founder_user_id=user_id,
        founder_alexander_id=await alexander_id_of(user_id),
        status=BusinessStatus.DRAFT.value,
        visibility=visibility,
        headquarters=headquarters,
        brand_color=_clean(payload.brand_color, 16),
        treasury_account_id="",  # set below to the business id itself
        settings=dict(DEFAULT_SETTINGS),
    )
    business.treasury_account_id = business.id
    if payload.logo_media_id:
        media = await db.media.find_one({"_id": payload.logo_media_id}, {"url": 1})
        if media:
            business.logo = {"media_id": media["_id"], "url": media.get("url")}
    try:
        await db.businesses.insert_one(business.to_mongo())
    except DuplicateKeyError:
        raise business_name_taken()

    # The founder is the first member and the initial 100% fictional owner.
    from . import business_hr_service
    await business_hr_service.seed_founder(business.id, user_id,
                                           alexander_id=business.founder_alexander_id)
    # One wallet row in the existing wallets collection — never a new wallet system.
    await business_treasury_service.ensure_treasury(business.id)

    await audit_service.record(
        "BUSINESS_CREATED", actor_user_id=user_id,
        metadata={"business_id": business.id, "business_code": business.business_code,
                  "category": category}, ip=ip,
    )
    await record_event(business.id, BusinessEventType.CREATED.value, actor_user_id=user_id,
                       message=f"{name} was founded",
                       metadata={"business_code": business.business_code})

    if capital:
        await business_treasury_service.contribute_capital(
            business.id, user_id, capital, note="Founding capital", ip=ip,
        )
        await activate(business.id, user_id, ip=ip)

    return await profile(business.id, user_id)


async def activate(business_id: str, user_id: str, ip: str | None = None) -> dict:
    business, _member = await require_permission(business_id, user_id, "EDIT_BUSINESS")
    if business.get("status") == BusinessStatus.ACTIVE.value:
        return await profile(business_id, user_id)
    if business.get("status") != BusinessStatus.DRAFT.value:
        raise business_invalid_state("Only a draft business can be launched.")
    capital = int(business.get("capital_contributed", "0") or 0)
    if capital < config.BUSINESS_MIN_CAPITAL_ALEX:
        raise business_invalid_state(
            f"Fund your business with at least {config.BUSINESS_MIN_CAPITAL_ALEX:,} ALEX "
            "before launching."
        )
    now = utcnow_iso()
    await db.businesses.update_one(
        {"_id": business_id, "status": BusinessStatus.DRAFT.value},
        {"$set": {"status": BusinessStatus.ACTIVE.value, "launched_at": now,
                  "status_reason": None, "updated_at": now}},
    )
    await add_xp(business_id, config.BUSINESS_XP["BUSINESS_LAUNCHED"], reason="LAUNCHED")
    await record_event(business_id, BusinessEventType.LAUNCHED.value, actor_user_id=user_id,
                       message=f"{business.get('name')} launched in Alexander")
    await audit_service.record("BUSINESS_LAUNCHED", actor_user_id=user_id,
                               metadata={"business_id": business_id}, ip=ip)
    await public_activity(business_id, user_id, "BUSINESS_LAUNCHED",
                          f"Launched {business.get('name')} in Alexander",
                          {"business_code": business.get("business_code")})
    await refresh_metrics(business_id)
    return await profile(business_id, user_id)


async def set_status(business_id: str, user_id: str, status: str, *, reason: str | None = None,
                     admin: bool = False, ip: str | None = None) -> dict:
    status = (status or "").upper()
    if status not in config.BUSINESS_STATUSES:
        raise invalid_request("Choose a valid business status.")
    if admin:
        business = await require(business_id)
        member = None
    else:
        permission = "CLOSE_BUSINESS" if status == BusinessStatus.CLOSED.value \
            else "MANAGE_SETTINGS"
        business, member = await require_permission(business_id, user_id, permission)
        if status == BusinessStatus.SUSPENDED.value:
            raise business_forbidden("Only Alexander moderation can suspend a business.")
        if business.get("status") == BusinessStatus.SUSPENDED.value:
            raise business_invalid_state("This business is under moderation review.")
    current = business.get("status")
    if status == current:
        return await profile(business_id, user_id)
    if status not in config.BUSINESS_STATUS_TRANSITIONS.get(current, []):
        raise business_invalid_state(f"A {str(current).lower()} business cannot become "
                                     f"{status.lower()}.")
    if status == BusinessStatus.CLOSED.value:
        await _prepare_closure(business, user_id, ip=ip)

    now = utcnow_iso()
    updates = {"status": status, "status_reason": _clean(reason, 500), "updated_at": now}
    if status == BusinessStatus.PAUSED.value:
        updates["paused_at"] = now
    if status == BusinessStatus.SUSPENDED.value:
        updates["suspended_at"] = now
    if status == BusinessStatus.CLOSED.value:
        updates["closed_at"] = now
    if status == BusinessStatus.ACTIVE.value and not business.get("launched_at"):
        updates["launched_at"] = now
    await db.businesses.update_one({"_id": business_id}, {"$set": updates})

    if status in (BusinessStatus.PAUSED.value, BusinessStatus.SUSPENDED.value,
                  BusinessStatus.CLOSED.value):
        # New economic activity stops; existing engagements stay settleable.
        await db.work_listings.update_many(
            {"employer_business_id": business_id, "status": "OPEN"},
            {"$set": {"status": "CLOSED", "closed_at": now, "updated_at": now}},
        )
    if status == BusinessStatus.CLOSED.value:
        await db.digital_products.update_many(
            {"business_id": business_id, "status": "PUBLISHED"},
            {"$set": {"status": "UNPUBLISHED", "updated_at": now}},
        )

    event_type = BusinessEventType.CLOSED.value if status == BusinessStatus.CLOSED.value \
        else BusinessEventType.STATUS_CHANGED.value
    await record_event(business_id, event_type, actor_user_id=user_id,
                       message=f"Status changed to {status}",
                       metadata={"from": current, "to": status, "reason": _clean(reason, 500),
                                 "admin": admin})
    await audit_service.record("BUSINESS_STATUS_CHANGED", actor_user_id=user_id,
                               metadata={"business_id": business_id, "from": current,
                                         "to": status, "admin": admin}, ip=ip)
    await notify_owners(business_id, f"{business.get('name')} is now {status.lower()}.",
                        event_key=f"BUSINESS_STATUS:{business_id}:{status}:{now}",
                        skip_user_id=user_id if not admin else None)
    await refresh_metrics(business_id)
    return await profile(business_id, user_id if not admin else None)


async def _prepare_closure(business: dict, user_id: str, ip: str | None = None):
    """Closure preserves all history. Open obligations must be settled first."""
    from . import business_treasury_service

    business_id = business["_id"]
    open_orders = await db.work_orders.count_documents(
        {"employer_business_id": business_id,
         "status": {"$in": ["IN_PROGRESS", "SUBMITTED", "REJECTED"]}})
    if open_orders:
        raise business_has_open_escrow()
    running_payroll = await db.business_payroll_runs.count_documents(
        {"business_id": business_id, "status": "PENDING"})
    if running_payroll:
        raise business_invalid_state("A payroll run is still in progress.")
    # Residual treasury returns to the founder through the existing economy.
    await business_treasury_service.settle_residual(business_id, business["founder_user_id"],
                                                    ip=ip)


# ---------------------------------------------------------------------------
# Profile updates
# ---------------------------------------------------------------------------

async def update_business(business_id: str, user_id: str, payload,
                          ip: str | None = None) -> dict:
    limit("BUSINESS_UPDATE", user_id)
    business, _member = await require_permission(
        business_id, user_id, "EDIT_BUSINESS",
        allow_statuses=["DRAFT", "ACTIVE", "PAUSED"],
    )
    updates: dict = {"updated_at": utcnow_iso()}
    if payload.short_name is not None:
        updates["short_name"] = _clean(payload.short_name, config.BUSINESS_SHORT_NAME_MAX_LENGTH)
    if payload.tagline is not None:
        updates["tagline"] = _clean(payload.tagline, config.BUSINESS_TAGLINE_MAX_LENGTH)
    if payload.description is not None:
        updates["description"] = _clean(payload.description,
                                        config.BUSINESS_DESCRIPTION_MAX_LENGTH)
    if payload.story is not None:
        updates["story"] = _clean(payload.story, config.BUSINESS_STORY_MAX_LENGTH)
    if payload.industry is not None:
        _category, industry = validate_definition(business.get("category"), payload.industry)
        updates["industry"] = industry
    if payload.brand_color is not None:
        updates["brand_color"] = _clean(payload.brand_color, 16)
    if payload.visibility is not None:
        visibility = payload.visibility.upper()
        if visibility not in config.BUSINESS_VISIBILITY_OPTIONS:
            raise invalid_request("Choose a valid business visibility.")
        updates["visibility"] = visibility
    for field, key in (("logo_media_id", "logo"), ("banner_media_id", "banner")):
        media_id = getattr(payload, field, None)
        if media_id:
            media = await db.media.find_one({"_id": media_id}, {"url": 1})
            if not media:
                raise invalid_request("That image is not available.")
            updates[key] = {"media_id": media["_id"], "url": media.get("url")}
    if payload.city_id is not None:
        headquarters = await resolve_headquarters(payload.city_id, payload.district_id,
                                                  payload.building_id)
        updates["headquarters"] = headquarters
        await record_event(business_id, BusinessEventType.HEADQUARTERS_CHANGED.value,
                           actor_user_id=user_id,
                           message=f"Headquarters moved to {headquarters.get('city_name')}",
                           metadata=headquarters)

    await db.businesses.update_one({"_id": business_id}, {"$set": updates})
    await record_event(business_id, BusinessEventType.PROFILE_UPDATED.value,
                       actor_user_id=user_id, message="Business profile updated",
                       metadata={"fields": sorted(k for k in updates if k != "updated_at")})
    await audit_service.record("BUSINESS_UPDATED", actor_user_id=user_id,
                               metadata={"business_id": business_id}, ip=ip)
    return await profile(business_id, user_id)


async def update_settings(business_id: str, user_id: str, payload,
                          ip: str | None = None) -> dict:
    business, _member = await require_permission(
        business_id, user_id, "MANAGE_SETTINGS",
        allow_statuses=["DRAFT", "ACTIVE", "PAUSED"],
    )
    settings = {**DEFAULT_SETTINGS, **(business.get("settings") or {})}
    for field in ("show_team", "show_finance_summary", "allow_contact", "allow_applications",
                  "show_on_city_page"):
        value = getattr(payload, field, None)
        if value is not None:
            settings[field] = bool(value)
    updates = {"settings": settings, "updated_at": utcnow_iso()}
    if payload.visibility is not None:
        visibility = payload.visibility.upper()
        if visibility not in config.BUSINESS_VISIBILITY_OPTIONS:
            raise invalid_request("Choose a valid business visibility.")
        updates["visibility"] = visibility
    await db.businesses.update_one({"_id": business_id}, {"$set": updates})
    await audit_service.record("BUSINESS_SETTINGS_UPDATED", actor_user_id=user_id,
                               metadata={"business_id": business_id}, ip=ip)
    return await profile(business_id, user_id)


# ---------------------------------------------------------------------------
# Views (privacy aware)
# ---------------------------------------------------------------------------

def _hq_view(business: dict) -> dict:
    hq = business.get("headquarters") or {}
    return {
        "city_id": hq.get("city_id"), "city": hq.get("city_name"),
        "country_id": hq.get("country_id"), "country": hq.get("country_name"),
        "district_id": hq.get("district_id"), "district": hq.get("district_name"),
        "building_id": hq.get("building_id"), "building": hq.get("building_name"),
    }


def card_view(business: dict) -> dict:
    """Directory card. Contains public information only."""
    return {
        "business_id": business["_id"],
        "business_code": business.get("business_code"),
        "name": business.get("name"),
        "short_name": business.get("short_name"),
        "tagline": business.get("tagline"),
        "category": business.get("category"),
        "category_label": (config.BUSINESS_CATEGORIES.get(business.get("category")) or {})
        .get("label"),
        "industry": business.get("industry"),
        "status": business.get("status"),
        "logo_url": (business.get("logo") or {}).get("url"),
        "brand_color": business.get("brand_color"),
        "headquarters": _hq_view(business),
        "level": business.get("level", 1),
        "level_label": business.get("level_label", "Startup"),
        "reputation": business.get("reputation_score", 50),
        "employees": business.get("employee_count", 0),
        "products": business.get("product_published_count", 0),
        "open_opportunities": business.get("work_open_count", 0),
        "followers": business.get("follower_count", 0),
        "founder_alexander_id": business.get("founder_alexander_id"),
        "created_at": business.get("created_at"),
        "launched_at": business.get("launched_at"),
    }


async def profile(business_id: str, viewer_user_id: str | None = None) -> dict:
    """Full business profile. Team and finance respect privacy settings."""
    from . import business_hr_service, business_treasury_service

    business = await require(business_id)
    member = await member_record(business_id, viewer_user_id) if viewer_user_id else None
    permissions = effective_permissions(member)
    is_member = bool(member and member.get("status") == BusinessMemberStatus.ACTIVE.value)
    settings = {**DEFAULT_SETTINGS, **(business.get("settings") or {})}

    private = business.get("visibility") == BusinessVisibility.PRIVATE.value
    draft = business.get("status") == BusinessStatus.DRAFT.value
    if (private or draft) and not is_member:
        # A private or unlaunched business is invisible to everyone else.
        if business.get("founder_user_id") != viewer_user_id:
            raise business_not_found()

    view = card_view(business)
    view.update({
        "description": business.get("description"),
        "story": business.get("story"),
        "visibility": business.get("visibility"),
        "banner_url": (business.get("banner") or {}).get("url"),
        "estimated_value": business.get("estimated_value", "0"),
        "estimated_value_label": "Alexander Estimated Business Value",
        "level_progress": level_progress(int(business.get("xp", 0))),
        "rating": {
            "count": business.get("review_count", 0),
            "average": round(int(business.get("review_total", 0))
                             / int(business.get("review_count", 1) or 1), 2)
            if business.get("review_count") else None,
        },
        "is_member": is_member,
        "my_role": member.get("role") if is_member else None,
        "my_permissions": permissions,
        "is_founder": business.get("founder_user_id") == viewer_user_id,
        "settings": settings if is_member else None,
        "can_contact": bool(settings.get("allow_contact")) and not is_member,
        "achievements": await achievements_for(business_id),
        "disclaimer": config.BUSINESS_DISCLAIMER,
    })

    if viewer_user_id:
        view["following"] = bool(await db.relationships.find_one(
            {"kind": FOLLOW_KIND, "actor_user_id": viewer_user_id,
             "target_user_id": business_id, "status": "ACTIVE"}, {"_id": 1}))
    else:
        view["following"] = False

    # Team is only listed when the business allows it, and each citizen's own
    # Phase 5 privacy and block rules are applied on top.
    if settings.get("show_team") or is_member:
        view["team"] = await business_hr_service.public_team(business_id, viewer_user_id,
                                                             include_private=is_member)
    else:
        view["team"] = {"items": [], "count": business.get("employee_count", 0),
                        "hidden": True}

    if "VIEW_FINANCE" in permissions:
        view["finance"] = await business_treasury_service.finance_summary(business_id)
    elif settings.get("show_finance_summary"):
        view["finance"] = {
            "revenue_total": business.get("revenue_total", "0"),
            "public": True,
        }
    else:
        view["finance"] = None

    view["opportunities"] = await open_opportunities(business_id, viewer_user_id)
    view["products"] = await business_products(business_id, viewer_user_id)
    view["activity"] = await activity_for(business_id, limit_count=10)
    return view


async def open_opportunities(business_id: str, viewer_user_id: str | None = None,
                             limit_count: int = 10) -> list[dict]:
    from . import work_service
    docs = await db.work_listings.find(
        {"employer_business_id": business_id, "status": "OPEN"}
    ).sort("created_at", -1).to_list(limit_count)
    return [await work_service.listing_view(d, viewer_user_id) for d in docs]


async def business_products(business_id: str, viewer_user_id: str | None = None,
                            limit_count: int = 12) -> list[dict]:
    from . import product_service
    docs = await db.digital_products.find(
        {"business_id": business_id, "status": "PUBLISHED"}
    ).sort("published_at", -1).to_list(limit_count)
    return [await product_service.product_view(d, viewer_user_id) for d in docs]


async def activity_for(business_id: str, limit_count: int = 20) -> list[dict]:
    docs = await db.business_events.find(
        {"business_id": business_id,
         "event_type": {"$nin": [
             BusinessEventType.CAPITAL_CONTRIBUTED.value,
             BusinessEventType.DISTRIBUTION_PAID.value,
             BusinessEventType.EXPENSE_RECORDED.value,
             BusinessEventType.PAYROLL_PROCESSED.value,
             BusinessEventType.OWNERSHIP_TRANSFER_REQUESTED.value,
         ]}}
    ).sort("created_at", -1).to_list(limit_count)
    return [
        {"event_id": d["_id"], "event_type": d.get("event_type"),
         "message": d.get("message"), "created_at": d.get("created_at")}
        for d in docs
    ]


# ---------------------------------------------------------------------------
# Discovery and directory
# ---------------------------------------------------------------------------

async def discover(viewer_user_id: str | None = None, *, q: str | None = None,
                   category: str | None = None, city: str | None = None,
                   country: str | None = None, industry: str | None = None,
                   hiring: bool = False, with_products: bool = False,
                   min_level: int | None = None, sort: str = "TRENDING",
                   page: int = 1, page_size: int = config.BUSINESS_PAGE_SIZE) -> dict:
    query: dict = {
        "status": {"$in": config.BUSINESS_DISCOVERABLE_STATUSES},
        "visibility": {"$in": [BusinessVisibility.PUBLIC.value,
                               BusinessVisibility.LIMITED.value]},
    }
    if q:
        term = re.escape(q.strip())
        query["$or"] = [
            {"name": {"$regex": term, "$options": "i"}},
            {"tagline": {"$regex": term, "$options": "i"}},
            {"business_code": {"$regex": term, "$options": "i"}},
        ]
    if category:
        query["category"] = category.upper()
    if industry:
        query["industry"] = industry.upper()
    if city:
        query["headquarters.city_id"] = city
    if country:
        query["headquarters.country_id"] = country
    if hiring:
        query["work_open_count"] = {"$gt": 0}
    if with_products:
        query["product_published_count"] = {"$gt": 0}
    if min_level:
        query["level"] = {"$gte": int(min_level)}

    sort_map = {
        "TRENDING": [("follower_count", -1), ("reputation_score", -1), ("created_at", -1)],
        "NEWEST": [("created_at", -1)],
        "REPUTATION": [("reputation_score", -1), ("level", -1)],
        "LEVEL": [("level", -1), ("xp", -1)],
        "EMPLOYEES": [("employee_count", -1)],
        "HIRING": [("work_open_count", -1)],
        "VALUE": [("level", -1), ("reputation_score", -1)],
    }
    order = sort_map.get((sort or "TRENDING").upper(), sort_map["TRENDING"])
    page_size = max(1, min(page_size, config.BUSINESS_PAGE_MAX_SIZE))
    total = await db.businesses.count_documents(query)
    docs = await db.businesses.find(query).sort(order).skip((page - 1) * page_size) \
        .to_list(page_size)
    return {
        "items": [card_view(d) for d in docs],
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": page * page_size < total,
    }


async def sections(viewer_user_id: str, section_size: int = 6) -> dict:
    """Curated discovery rails for the business directory."""
    async def rail(**kwargs):
        result = await discover(viewer_user_id, page_size=section_size, **kwargs)
        return result["items"]

    return {
        "hiring": await rail(hiring=True, sort="HIRING"),
        "notable": await rail(sort="REPUTATION"),
        "new": await rail(sort="NEWEST"),
        "with_products": await rail(with_products=True, sort="TRENDING"),
    }


async def my_businesses(user_id: str) -> dict:
    memberships = await db.business_members.find(
        {"user_id": user_id, "status": {"$in": [BusinessMemberStatus.ACTIVE.value,
                                                BusinessMemberStatus.INVITED.value,
                                                BusinessMemberStatus.ON_LEAVE.value]}}
    ).sort("created_at", -1).to_list(200)
    owned: list[dict] = []
    employed: list[dict] = []
    invites: list[dict] = []
    for membership in memberships:
        business = await get(membership["business_id"])
        if not business:
            continue
        card = card_view(business)
        card["my_role"] = membership.get("role")
        card["my_role_label"] = role_definition(membership.get("role", "")).get("label")
        card["my_status"] = membership.get("status")
        card["my_title"] = membership.get("title")
        card["my_salary"] = membership.get("salary", "0")
        card["my_permissions"] = effective_permissions(membership)
        if membership.get("status") == BusinessMemberStatus.INVITED.value:
            card["member_id"] = membership["_id"]
            invites.append(card)
        elif is_owner_role(membership.get("role", "")):
            owned.append(card)
        else:
            employed.append(card)

    revenue = 0
    for card in owned:
        doc = await get(card["business_id"]) or {}
        revenue += int(doc.get("revenue_total", "0") or 0)
    return {
        "owned": owned,
        "employed": employed,
        "invites": invites,
        "summary": {
            "owned_count": len(owned),
            "employed_count": len(employed),
            "invite_count": len(invites),
            "total_revenue": str(revenue),
            "can_create": len(owned) < config.BUSINESS_MAX_PER_CITIZEN,
        },
    }


async def city_businesses(city_id: str, viewer_user_id: str | None = None,
                          limit_count: int = 8) -> dict:
    """Businesses headquartered in an existing Phase 4 city."""
    query = {
        "headquarters.city_id": city_id,
        "status": {"$in": config.BUSINESS_DISCOVERABLE_STATUSES},
        "visibility": {"$in": [BusinessVisibility.PUBLIC.value,
                               BusinessVisibility.LIMITED.value]},
        "settings.show_on_city_page": {"$ne": False},
    }
    total = await db.businesses.count_documents(query)
    docs = await db.businesses.find(query).sort(
        [("reputation_score", -1), ("level", -1)]).to_list(limit_count)
    hiring = await db.businesses.count_documents({**query, "work_open_count": {"$gt": 0}})
    return {"items": [card_view(d) for d in docs], "total": total, "hiring": hiring}


# ---------------------------------------------------------------------------
# Social: following uses the existing Phase 5 relationships collection
# ---------------------------------------------------------------------------

async def follow(user_id: str, business_id: str, ip: str | None = None) -> dict:
    limit("BUSINESS_ACTION", user_id)
    business = await require(business_id)
    if business.get("status") not in config.BUSINESS_DISCOVERABLE_STATUSES:
        raise business_invalid_state("This business cannot be followed right now.")
    if await social_service.is_blocked(user_id, business["founder_user_id"]):
        raise business_forbidden("This business is not available to you.")
    now = utcnow_iso()
    await db.relationships.update_one(
        {"kind": FOLLOW_KIND, "actor_user_id": user_id, "target_user_id": business_id},
        {"$setOnInsert": {"_id": new_id(), "created_at": now},
         "$set": {"status": "ACTIVE", "updated_at": now}},
        upsert=True,
    )
    await refresh_metrics(business_id)
    await notify_owners(business_id, f"A citizen started following {business.get('name')}.",
                        event_key=f"BUSINESS_FOLLOW:{business_id}:{user_id}",
                        actor_user_id=user_id, skip_user_id=user_id)
    await audit_service.record("BUSINESS_FOLLOWED", actor_user_id=user_id,
                               metadata={"business_id": business_id}, ip=ip)
    return {"following": True, "followers": (await get(business_id) or {})
            .get("follower_count", 0)}


async def unfollow(user_id: str, business_id: str, ip: str | None = None) -> dict:
    await require(business_id)
    await db.relationships.update_one(
        {"kind": FOLLOW_KIND, "actor_user_id": user_id, "target_user_id": business_id},
        {"$set": {"status": "REMOVED", "updated_at": utcnow_iso()}},
    )
    await refresh_metrics(business_id)
    await audit_service.record("BUSINESS_UNFOLLOWED", actor_user_id=user_id,
                               metadata={"business_id": business_id}, ip=ip)
    return {"following": False, "followers": (await get(business_id) or {})
            .get("follower_count", 0)}


async def contact_target(business_id: str, viewer_user_id: str) -> dict:
    """Resolves the citizen who receives enquiries for this business.

    Messaging itself stays entirely inside the Phase 5 messaging service: this
    only tells the client which citizen the conversation is with.
    """
    business = await require(business_id)
    settings = {**DEFAULT_SETTINGS, **(business.get("settings") or {})}
    if not settings.get("allow_contact"):
        raise business_forbidden("This business is not accepting enquiries.")
    contact_user_id = business["founder_user_id"]
    for candidate in await owner_user_ids(business_id):
        contact_user_id = candidate
        if candidate == business["founder_user_id"]:
            break
    if contact_user_id == viewer_user_id:
        raise business_forbidden("You already represent this business.")
    await social_service.require_interactable(viewer_user_id, contact_user_id)
    return {
        "business_id": business_id,
        "business_name": business.get("name"),
        "alexander_id": await alexander_id_of(contact_user_id),
    }


# ---------------------------------------------------------------------------
# Hooks used by the existing Phase 6 services (work and products)
# ---------------------------------------------------------------------------

async def on_work_created(business_id: str, listing: dict, actor_user_id: str):
    await add_xp(business_id, config.BUSINESS_XP["WORK_LISTING_CREATED"], reason="WORK_CREATED")
    await record_event(business_id, BusinessEventType.WORK_CREATED.value,
                       actor_user_id=actor_user_id,
                       message=f"Opened an opportunity: {listing.get('title')}",
                       metadata={"listing_id": listing.get("_id") or listing.get("id"),
                                 "reward": listing.get("reward")})
    business = await get(business_id)
    if business:
        await public_activity(business_id, actor_user_id, "BUSINESS_WORK_CREATED",
                              f"{business.get('name')} opened a new opportunity",
                              {"title": listing.get("title")})
    await refresh_metrics(business_id)


async def on_work_completed(business_id: str, order: dict, reward: int, worker_user_id: str):
    await add_xp(business_id, config.BUSINESS_XP["WORK_COMPLETED"], reason="WORK_COMPLETED")
    await note_engagement_city(business_id, order.get("city_id"))
    await db.business_members.update_one(
        {"business_id": business_id, "user_id": worker_user_id},
        {"$inc": {"work_completed": 1}},
    )
    await record_event(business_id, BusinessEventType.WORK_COMPLETED.value,
                       target_user_id=worker_user_id,
                       message=f"Completed work: {order.get('title')}",
                       metadata={"work_order_id": order.get("_id"), "reward": str(reward)})
    await refresh_metrics(business_id)


async def on_product_published(business_id: str, product: dict, actor_user_id: str):
    await add_xp(business_id, config.BUSINESS_XP["PRODUCT_PUBLISHED"], reason="PRODUCT_PUBLISHED")
    await record_event(business_id, BusinessEventType.PRODUCT_PUBLISHED.value,
                       actor_user_id=actor_user_id,
                       message=f"Published a product: {product.get('title')}",
                       metadata={"product_id": product.get("_id")})
    business = await get(business_id)
    if business:
        await public_activity(business_id, actor_user_id, "BUSINESS_PRODUCT_PUBLISHED",
                              f"{business.get('name')} launched {product.get('title')}",
                              {"product_id": product.get("_id")})
    await refresh_metrics(business_id)


async def on_product_sale(business_id: str, product: dict, price: int, buyer_user_id: str):
    await add_xp(business_id, config.BUSINESS_XP["PRODUCT_SALE"], reason="PRODUCT_SALE")
    await record_event(business_id, BusinessEventType.PRODUCT_SOLD.value,
                       target_user_id=buyer_user_id,
                       message=f"Sold {product.get('title')}",
                       metadata={"product_id": product.get("_id"), "price": str(price)})
    await refresh_metrics(business_id)


async def on_work_review(business_id: str, rating: int):
    await db.businesses.update_one(
        {"_id": business_id},
        {"$inc": {"review_total": int(rating), "review_count": 1},
         "$set": {"updated_at": utcnow_iso()}},
    )
    await refresh_metrics(business_id)


async def register_revenue_xp(business_id: str, amount: int):
    """XP for settled revenue, granted per whole million ALEX."""
    millions = int(amount) // 1000000
    if millions:
        await add_xp(business_id, millions * config.BUSINESS_XP_PER_MILLION_REVENUE,
                     reason="REVENUE")


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

async def dashboard(business_id: str, user_id: str) -> dict:
    from . import business_hr_service, business_treasury_service

    business, member = await require_permission(business_id, user_id)
    permissions = effective_permissions(member)
    view = await profile(business_id, user_id)

    listings = await db.work_listings.find(
        {"employer_business_id": business_id}
    ).sort("created_at", -1).to_list(30)
    from . import work_service
    orders = await db.work_orders.find(
        {"employer_business_id": business_id}
    ).sort("created_at", -1).to_list(30)

    applications: list[dict] = []
    if "MANAGE_WORK" in permissions or "APPROVE_WORK" in permissions:
        docs = await db.work_applications.find(
            {"employer_business_id": business_id, "status": {"$in": ["APPLIED", "SHORTLISTED"]}}
        ).sort("created_at", -1).to_list(40)
        for doc in docs:
            listing = await db.work_listings.find_one({"_id": doc["listing_id"]}, {"title": 1})
            applications.append({
                "application_id": doc["_id"],
                "listing_id": doc.get("listing_id"),
                "listing_title": (listing or {}).get("title"),
                "worker_alexander_id": doc.get("worker_alexander_id"),
                "message": doc.get("message"),
                "status": doc.get("status"),
                "created_at": doc.get("created_at"),
            })

    products = await db.digital_products.find(
        {"business_id": business_id}).sort("created_at", -1).to_list(30)
    from . import product_service

    dashboard_view = {
        "business": view,
        "permissions": permissions,
        "work": {
            "listings": [await work_service.listing_view(d, user_id) for d in listings],
            "orders": [work_service.order_view(d, user_id) for d in orders],
            "applications": applications,
        },
        "products": [await product_service.product_view(d, user_id) for d in products],
        "team": await business_hr_service.team(business_id, user_id),
        "ownership": await business_hr_service.ownership_view(business_id, user_id),
        "events": await activity_for(business_id, limit_count=25),
        "metrics": {
            "level": business.get("level", 1),
            "level_label": business.get("level_label"),
            "level_progress": level_progress(int(business.get("xp", 0))),
            "reputation": business.get("reputation_score", 50),
            "employees": business.get("employee_count", 0),
            "open_opportunities": business.get("work_open_count", 0),
            "completed_work": business.get("work_completed_count", 0),
            "products": business.get("product_published_count", 0),
            "product_sales": business.get("product_sales_count", 0),
            "followers": business.get("follower_count", 0),
            "estimated_value": business.get("estimated_value", "0"),
            "age_months": _age_months(business.get("launched_at") or business.get("created_at")),
            "cities_engaged": len(business.get("engaged_city_ids") or []),
        },
    }
    if "VIEW_FINANCE" in permissions:
        dashboard_view["finance"] = await business_treasury_service.finance_view(
            business_id, user_id)
    return dashboard_view


# ---------------------------------------------------------------------------
# Command Center block (composed into the existing Phase 6 endpoint)
# ---------------------------------------------------------------------------

async def command_center_block(user_id: str) -> dict:
    mine = await my_businesses(user_id)
    treasury_total = 0
    from . import business_treasury_service
    for card in mine["owned"]:
        wallet = await business_treasury_service.treasury_wallet(card["business_id"])
        if wallet:
            treasury_total += int(wallet.get("available", "0")) + int(wallet.get("locked", "0"))
    hiring = sum(int(card.get("open_opportunities", 0)) for card in mine["owned"])
    employees = sum(int(card.get("employees", 0) or 0) for card in mine["owned"])
    recent: list[dict] = []
    for card in mine["owned"][:3]:
        for event in await activity_for(card["business_id"], limit_count=3):
            recent.append({**event, "business_name": card["name"],
                           "business_id": card["business_id"]})
    recent.sort(key=lambda e: e.get("created_at") or "", reverse=True)
    return {
        "summary": {
            **mine["summary"],
            "treasury_total": str(treasury_total),
            "open_opportunities": hiring,
            "employees": employees,
        },
        "owned": mine["owned"][:4],
        "employed": mine["employed"][:4],
        "invites": mine["invites"],
        "recent_activity": recent[:6],
    }
