"""The public citizen read model of the Alexander digital society.

Everything here is derived: portfolio value, assets, visited cities, home and
location are always read from the Phase 2/3/4 systems. This module owns no
money, no ownership, no location and no identity — only presentation, privacy
and discovery.

Privacy rules are applied server-side. Private data never leaves the backend to
be hidden by the frontend.
"""
import logging
import re
from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import citizen_not_found, invalid_request
from ..models import (
    Asset, CitizenProfile, ProfileVisibility, UserSettings, utcnow_iso,
)
from . import asset_service, audit_service, badge_service, social_service

logger = logging.getLogger("alexander.citizens")

DIRECTORY_CATEGORIES = [
    "ALL", "NEARBY", "RECENTLY_JOINED", "RECENTLY_ACTIVE", "EXPLORERS",
    "COLLECTORS", "PROPERTY_OWNERS", "POPULAR",
]


# ---------------------------------------------------------------------------
# Profile document + presence
# ---------------------------------------------------------------------------

async def ensure_profile(user_id: str) -> CitizenProfile:
    doc = await db.citizen_profiles.find_one({"user_id": user_id})
    if doc:
        return CitizenProfile.from_mongo(doc)
    profile = CitizenProfile(user_id=user_id, last_seen_at=utcnow_iso())
    try:
        await db.citizen_profiles.insert_one(profile.to_mongo())
    except DuplicateKeyError:
        profile = CitizenProfile.from_mongo(await db.citizen_profiles.find_one({"user_id": user_id}))
    from . import activity_service
    await activity_service.ensure_join_event(user_id)
    return profile


async def read_profile(user_id: str) -> CitizenProfile:
    """Read-only variant — never writes while rendering another citizen."""
    doc = await db.citizen_profiles.find_one({"user_id": user_id})
    return CitizenProfile.from_mongo(doc) if doc else CitizenProfile(user_id=user_id)


async def read_settings(user_id: str) -> UserSettings:
    """Read-only settings with Phase 5 defaults for citizens created earlier."""
    doc = await db.settings.find_one({"user_id": user_id})
    return UserSettings.from_mongo(doc) if doc else UserSettings(user_id=user_id)


async def touch_presence(user_id: str):
    now = utcnow_iso()
    result = await db.citizen_profiles.update_one(
        {"user_id": user_id}, {"$set": {"last_seen_at": now, "updated_at": now}}
    )
    if result.matched_count == 0:
        await ensure_profile(user_id)


def _seconds_since(iso: str | None) -> float | None:
    if not iso:
        return None
    try:
        stamp = datetime.fromisoformat(iso)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - stamp).total_seconds()


def presence_status(last_seen_at: str | None) -> str:
    elapsed = _seconds_since(last_seen_at)
    if elapsed is None:
        return "OFFLINE"
    if elapsed <= config.PRESENCE_ONLINE_WINDOW_SECONDS:
        return "ONLINE"
    if elapsed <= config.PRESENCE_RECENT_WINDOW_SECONDS:
        return "RECENTLY_ACTIVE"
    return "OFFLINE"


def presence_label(status: str, city_name: str | None, world_presence: str | None) -> str | None:
    if status == "OFFLINE":
        return None
    if world_presence == "AT_HOME":
        return "At home"
    if status == "ONLINE":
        return f"Online in {city_name}" if city_name else "Online"
    return f"Recently active in {city_name}" if city_name else "Recently active"


# ---------------------------------------------------------------------------
# Visibility
# ---------------------------------------------------------------------------

def effective_visibility(settings: UserSettings) -> str:
    """Phase 1 `profile_public` still wins — existing choices are preserved."""
    if not settings.profile_public:
        return ProfileVisibility.PRIVATE.value
    visibility = settings.profile_visibility or config.DEFAULT_PROFILE_VISIBILITY
    if visibility not in config.PROFILE_VISIBILITY_OPTIONS:
        return config.DEFAULT_PROFILE_VISIBILITY
    return visibility


async def viewer_visibility(target_user_id: str, viewer_user_id: str | None,
                            settings: UserSettings) -> str:
    """What this specific viewer is allowed to see."""
    if viewer_user_id and viewer_user_id == target_user_id:
        return ProfileVisibility.PUBLIC.value
    visibility = effective_visibility(settings)
    if visibility == ProfileVisibility.LIMITED.value and viewer_user_id and \
            await social_service.are_connected(viewer_user_id, target_user_id):
        return ProfileVisibility.PUBLIC.value
    return visibility


async def is_discoverable(target_user_id: str, viewer_user_id: str | None,
                          settings: UserSettings | None = None) -> bool:
    settings = settings or await read_settings(target_user_id)
    if effective_visibility(settings) == ProfileVisibility.PRIVATE.value:
        return False
    if not settings.discoverable:
        return False
    if viewer_user_id and viewer_user_id != target_user_id and \
            await social_service.is_blocked(viewer_user_id, target_user_id):
        return False
    return True


async def _world_state(user_id: str) -> dict:
    return await db.citizen_world.find_one({"user_id": user_id}) or {}


async def _visible_city(target_user_id: str, viewer_user_id: str | None,
                        settings: UserSettings, world: dict) -> dict | None:
    """Phase 4 location privacy stays authoritative; social only consumes it."""
    city_id = world.get("current_city_id")
    if not city_id:
        return None
    is_self = bool(viewer_user_id) and viewer_user_id == target_user_id
    if not is_self:
        if not settings.show_current_city:
            return None
        location_visibility = world.get("location_visibility") or \
            config.DEFAULT_LOCATION_VISIBILITY
        if location_visibility == "PRIVATE":
            return None
        if location_visibility == "FRIENDS_ONLY":
            if not viewer_user_id or not await social_service.are_connected(
                    viewer_user_id, target_user_id):
                return None
    city = await db.cities.find_one({"_id": city_id}, {"name": 1, "code": 1, "country_id": 1})
    if not city:
        return None
    country = await db.countries.find_one({"_id": city.get("country_id")}, {"name": 1})
    return {"city_id": city["_id"], "city": city.get("name"), "city_code": city.get("code"),
            "country": (country or {}).get("name")}


# ---------------------------------------------------------------------------
# Derived lifestyle statistics (never client-supplied)
# ---------------------------------------------------------------------------

async def lifestyle(user_id: str) -> dict:
    portfolio = await asset_service.portfolio(user_id)
    visits = await db.visits.find({"user_id": user_id}, {"country_id": 1}).to_list(500)
    countries = {v.get("country_id") for v in visits if v.get("country_id")}
    world = await _world_state(user_id)
    return {
        "assets": portfolio["total_assets"],
        "digital_portfolio": portfolio["estimated_current_value"],
        "currency": portfolio["currency"],
        "by_category": portfolio["by_category"],
        "cities_visited": len(visits),
        "countries_visited": len(countries),
        "journeys": await db.travels.count_documents({"user_id": user_id, "status": "ARRIVED"}),
        "has_home": bool(world.get("home_asset_id")),
        "disclaimer": config.SOCIAL_DISCLAIMER,
    }


async def featured_assets(target_user_id: str, viewer_user_id: str | None,
                          settings: UserSettings | None = None) -> list[dict]:
    """Only explicitly featured holdings, and only while still owned."""
    settings = settings or await read_settings(target_user_id)
    is_self = bool(viewer_user_id) and viewer_user_id == target_user_id
    if not is_self and not settings.show_asset_showcase:
        return []
    profile = await read_profile(target_user_id)
    ids = (profile.featured_asset_ids or [])[:config.FEATURED_ASSETS_MAX]
    if not ids:
        return []
    query = {"_id": {"$in": ids}, "owner_user_id": target_user_id}
    if not is_self:
        query["visibility"] = "PUBLIC"
    docs = await db.assets.find(query).to_list(config.FEATURED_ASSETS_MAX)
    order = {asset_id: index for index, asset_id in enumerate(ids)}
    docs.sort(key=lambda d: order.get(d["_id"], 99))
    out = []
    for doc in docs:
        listing = await asset_service.active_listing_for(doc["_id"])
        out.append(await asset_service.public_view(
            Asset.from_mongo(doc), viewer_user_id=viewer_user_id, listing=listing
        ))
    return out


async def _home_view(target_user_id: str, viewer_user_id: str | None,
                     settings: UserSettings, world: dict) -> dict | None:
    """Home is described, never located precisely for other citizens."""
    if not world.get("home_asset_id"):
        return None
    is_self = bool(viewer_user_id) and viewer_user_id == target_user_id
    asset = await db.assets.find_one(
        {"_id": world["home_asset_id"], "owner_user_id": target_user_id},
        {"name": 1, "asset_type": 1, "asset_code": 1, "location": 1},
    )
    if not asset:
        return None  # sold: Phase 4 remains authoritative, nothing stale is shown
    if is_self:
        return {"name": asset.get("name"), "asset_type": asset.get("asset_type"),
                "city": (asset.get("location") or {}).get("city"), "private": False}
    if not settings.show_current_city or \
            (world.get("location_visibility") or "PRIVATE") == "PRIVATE":
        return {"private": True}
    return {"name": asset.get("name"), "asset_type": asset.get("asset_type"),
            "city": (asset.get("location") or {}).get("city"), "private": False}


# ---------------------------------------------------------------------------
# Citizen card (directory, nearby, followers, connections)
# ---------------------------------------------------------------------------

async def card(target_user_id: str, viewer_user_id: str | None = None, *,
               identity: dict | None = None, with_relationship: bool = True) -> dict | None:
    identity = identity or await db.alexander_identities.find_one(
        {"user_id": target_user_id}, {"alexander_id": 1, "created_at": 1}
    )
    if not identity:
        return None

    settings = await read_settings(target_user_id)
    visibility = await viewer_visibility(target_user_id, viewer_user_id, settings)
    avatar = await db.avatars.find_one({"user_id": target_user_id}, {"image_url": 1})
    profile = await read_profile(target_user_id)
    is_self = bool(viewer_user_id) and viewer_user_id == target_user_id

    base = {
        "alexander_id": identity["alexander_id"],
        "avatar_url": (avatar or {}).get("image_url"),
        "visibility": visibility,
        "is_self": is_self,
    }
    if with_relationship and viewer_user_id:
        base["relationship"] = await social_service.relationship_state(
            viewer_user_id, target_user_id
        )

    if visibility == ProfileVisibility.PRIVATE.value and not is_self:
        base.update({"private": True, "digital_title": "Private Citizen"})
        return base

    base["digital_title"] = profile.digital_title
    if settings.show_badges or is_self:
        base["badges"] = [badge_service.definition_view(code)
                          for code in await badge_service.badge_codes(target_user_id)][:3]
    if settings.show_online_status or is_self:
        status = presence_status(profile.last_seen_at)
        base["presence"] = status
    else:
        base["presence"] = None

    if visibility == ProfileVisibility.LIMITED.value and not is_self:
        base["limited"] = True
        return base

    world = await _world_state(target_user_id)
    location = await _visible_city(target_user_id, viewer_user_id, settings, world)
    base["location"] = location
    if base.get("presence"):
        base["presence_label"] = presence_label(
            base["presence"], (location or {}).get("city"), world.get("presence")
        )
    if settings.show_asset_showcase or is_self:
        stats = await lifestyle(target_user_id)
        base["lifestyle"] = {
            "assets": stats["assets"],
            "digital_portfolio": stats["digital_portfolio"],
            "cities_visited": stats["cities_visited"],
            "countries_visited": stats["countries_visited"],
        }
    if settings.show_connection_counts or is_self:
        base["counts"] = await social_service.counts(target_user_id)
    try:
        from . import career_service
        career = await career_service.read_career(target_user_id)
        if career.show_career or is_self:
            base["career"] = {"title": career.title, "career_level": career.career_level,
                              "reputation": await career_service.reputation(target_user_id)}
    except Exception:  # pragma: no cover
        pass
    return base


# ---------------------------------------------------------------------------
# Public citizen profile
# ---------------------------------------------------------------------------

async def public_profile(alexander_id: str, viewer_user_id: str | None = None) -> dict:
    identity = await social_service.resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    is_self = bool(viewer_user_id) and viewer_user_id == target_user_id

    # Blocked interactions are generic: the API never confirms a block exists.
    if viewer_user_id and not is_self and \
            await social_service.is_blocked(viewer_user_id, target_user_id):
        raise citizen_not_found()

    if is_self:
        await ensure_profile(target_user_id)
        await badge_service.sync(target_user_id)

    settings = await read_settings(target_user_id)
    visibility = await viewer_visibility(target_user_id, viewer_user_id, settings)
    profile = await read_profile(target_user_id)
    avatar = await db.avatars.find_one({"user_id": target_user_id}, {"image_url": 1})

    view: dict = {
        "alexander_id": identity["alexander_id"],
        "avatar_url": (avatar or {}).get("image_url"),
        "visibility": visibility,
        "is_self": is_self,
        "relationship": await social_service.relationship_state(viewer_user_id, target_user_id)
        if viewer_user_id else None,
        "disclaimer": config.SOCIAL_DISCLAIMER,
    }

    if visibility == ProfileVisibility.PRIVATE.value and not is_self:
        view.update({"private": True, "digital_title": "Private Citizen"})
        return view

    view["digital_title"] = profile.digital_title
    view["bio"] = profile.bio
    if settings.show_join_date or is_self:
        view["member_since"] = identity.get("created_at")
    if settings.show_badges or is_self:
        view["badges"] = await badge_service.badges_for(target_user_id)
    if settings.show_connection_counts or is_self:
        view["counts"] = await social_service.counts(target_user_id)
    if settings.show_online_status or is_self:
        view["presence"] = presence_status(profile.last_seen_at)

    if visibility == ProfileVisibility.LIMITED.value and not is_self:
        view["limited"] = True
        return view

    world = await _world_state(target_user_id)
    location = await _visible_city(target_user_id, viewer_user_id, settings, world)
    view["location"] = location
    view["home"] = await _home_view(target_user_id, viewer_user_id, settings, world)
    if view.get("presence"):
        view["presence_label"] = presence_label(
            view["presence"], (location or {}).get("city"), world.get("presence")
        )

    stats = await lifestyle(target_user_id)
    if settings.show_asset_showcase or is_self:
        view["lifestyle"] = stats
        view["featured_assets"] = await featured_assets(target_user_id, viewer_user_id, settings)
    else:
        view["lifestyle"] = {"cities_visited": stats["cities_visited"],
                             "countries_visited": stats["countries_visited"],
                             "disclaimer": stats["disclaimer"]}
        view["featured_assets"] = []

    if settings.show_visited_locations or is_self:
        visits = await db.visits.find({"user_id": target_user_id}) \
            .sort("last_visited_at", -1).to_list(24)
        view["visited_locations"] = [
            {"city": v.get("city_name"), "country": v.get("country_name"),
             "visit_count": v.get("visit_count", 1), "last_visited_at": v.get("last_visited_at")}
            for v in visits
        ]
    else:
        view["visited_locations"] = None

    view["show_activity"] = bool(settings.show_activity) or is_self

    # Phase 6: career, skills, reputation and creations — privacy still governed
    # by the Phase 5 profile visibility resolved above.
    try:
        from . import career_service, product_service
        view["career"] = await career_service.public_career(
            target_user_id, viewer_user_id, visibility
        )
        career = await career_service.read_career(target_user_id)
        view["products"] = await product_service.public_products(target_user_id) \
            if (career.show_products or is_self) else []
    except Exception:  # pragma: no cover - career is additive to the profile
        view["career"] = None
        view["products"] = []
    return view


async def update_social_profile(user_id: str, payload, ip: str | None = None) -> dict:
    """Citizen-authored content only. Stats and badges can never be submitted."""
    await ensure_profile(user_id)
    updates: dict = {"updated_at": utcnow_iso()}

    if payload.digital_title is not None:
        title = _sanitize(payload.digital_title, config.DIGITAL_TITLE_MAX_LENGTH)
        updates["digital_title"] = title or None
    if payload.bio is not None:
        updates["bio"] = _sanitize(payload.bio, config.PROFILE_BIO_MAX_LENGTH) or None
    if payload.featured_asset_ids is not None:
        ids = payload.featured_asset_ids[:config.FEATURED_ASSETS_MAX]
        owned = await db.assets.find(
            {"_id": {"$in": ids}, "owner_user_id": user_id}, {"_id": 1}
        ).to_list(config.FEATURED_ASSETS_MAX) if ids else []
        owned_ids = {d["_id"] for d in owned}
        if ids and len(owned_ids) != len(set(ids)):
            raise invalid_request("You can only feature assets you currently own.")
        updates["featured_asset_ids"] = [i for i in ids if i in owned_ids]

    await db.citizen_profiles.update_one({"user_id": user_id}, {"$set": updates})
    await audit_service.record(
        audit_service.SOCIAL_PROFILE_UPDATED, actor_user_id=user_id,
        metadata={"fields": [k for k in updates if k != "updated_at"]}, ip=ip,
    )
    return await my_social_profile(user_id)


def _sanitize(value: str, maximum: int) -> str:
    """No HTML is ever accepted from citizens."""
    cleaned = re.sub(r"<[^>]*>", "", value or "")
    cleaned = re.sub(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f]", "", cleaned)
    return cleaned.strip()[:maximum]


async def my_social_profile(user_id: str) -> dict:
    profile = await ensure_profile(user_id)
    await badge_service.sync(user_id)
    settings = await read_settings(user_id)
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    owned = await db.assets.find(
        {"owner_user_id": user_id},
        {"asset_code": 1, "name": 1, "category": 1, "asset_type": 1, "current_value": 1,
         "media": 1, "location": 1},
    ).sort("created_at", -1).to_list(200)
    return {
        "alexander_id": (identity or {}).get("alexander_id"),
        "digital_title": profile.digital_title,
        "bio": profile.bio,
        "featured_asset_ids": [i for i in (profile.featured_asset_ids or [])
                               if i in {d["_id"] for d in owned}],
        "featured_limit": config.FEATURED_ASSETS_MAX,
        "title_max_length": config.DIGITAL_TITLE_MAX_LENGTH,
        "bio_max_length": config.PROFILE_BIO_MAX_LENGTH,
        "suggested_titles": config.SUGGESTED_DIGITAL_TITLES,
        "visibility": effective_visibility(settings),
        "presence": presence_status(profile.last_seen_at),
        "badges": await badge_service.badges_for(user_id),
        "lifestyle": await lifestyle(user_id),
        "counts": await social_service.counts(user_id),
        "ownable_assets": [
            {"asset_id": d["_id"], "asset_code": d.get("asset_code"), "name": d.get("name"),
             "category": d.get("category"), "asset_type": d.get("asset_type"),
             "current_value": d.get("current_value"), "media": d.get("media") or {},
             "city": (d.get("location") or {}).get("city")}
            for d in owned
        ],
    }


# ---------------------------------------------------------------------------
# Discovery: directory, search, nearby, city
# ---------------------------------------------------------------------------

async def _filter_visible(user_ids: list[str], viewer_user_id: str) -> list[str]:
    blocked = await social_service.blocked_user_ids(viewer_user_id)
    out: list[str] = []
    seen: set[str] = set()
    for user_id in user_ids:
        if user_id in seen or user_id in blocked:
            continue
        seen.add(user_id)
        if user_id == viewer_user_id:
            continue
        settings = await read_settings(user_id)
        if not await is_discoverable(user_id, viewer_user_id, settings):
            continue
        out.append(user_id)
    return out


async def _active_user_ids(candidate_ids: list[str] | None = None) -> set[str]:
    query: dict = {"status": "ACTIVE", "onboarding_status": "COMPLETED"}
    if candidate_ids is not None:
        query["_id"] = {"$in": candidate_ids}
    docs = await db.users.find(query, {"_id": 1}).to_list(config.CITIZEN_SCAN_LIMIT)
    return {d["_id"] for d in docs}


async def _candidates(category: str, viewer_user_id: str) -> list[str]:
    scan = config.CITIZEN_SCAN_LIMIT

    if category == "POPULAR":
        pipeline = [
            {"$match": {"kind": "FOLLOW", "status": "ACTIVE"}},
            {"$group": {"_id": "$target_user_id", "followers": {"$sum": 1}}},
            {"$sort": {"followers": -1}},
            {"$limit": scan},
        ]
        return [d["_id"] async for d in db.relationships.aggregate(pipeline)]

    if category == "EXPLORERS":
        pipeline = [
            {"$group": {"_id": "$user_id", "cities": {"$sum": 1}}},
            {"$match": {"cities": {"$gte": config.WORLD_EXPLORER_MIN_CITIES}}},
            {"$sort": {"cities": -1}},
            {"$limit": scan},
        ]
        return [d["_id"] async for d in db.visits.aggregate(pipeline)]

    if category == "COLLECTORS":
        pipeline = [
            {"$match": {"owner_user_id": {"$ne": None}}},
            {"$group": {"_id": {"owner": "$owner_user_id", "category": "$category"}}},
            {"$group": {"_id": "$_id.owner", "types": {"$sum": 1}}},
            {"$match": {"types": {"$gte": config.COLLECTOR_MIN_CATEGORIES}}},
            {"$sort": {"types": -1}},
            {"$limit": scan},
        ]
        return [d["_id"] async for d in db.assets.aggregate(pipeline)]

    if category == "PROPERTY_OWNERS":
        pipeline = [
            {"$match": {"owner_user_id": {"$ne": None}, "category": "PROPERTY"}},
            {"$group": {"_id": "$owner_user_id", "properties": {"$sum": 1}}},
            {"$sort": {"properties": -1}},
            {"$limit": scan},
        ]
        return [d["_id"] async for d in db.assets.aggregate(pipeline)]

    if category == "RECENTLY_ACTIVE":
        docs = await db.citizen_profiles.find(
            {"last_seen_at": {"$ne": None}}, {"user_id": 1}
        ).sort("last_seen_at", -1).to_list(scan)
        return [d["user_id"] for d in docs]

    if category == "NEARBY":
        world = await _world_state(viewer_user_id)
        city_id = world.get("current_city_id")
        if not city_id:
            return []
        docs = await db.citizen_world.find(
            {"current_city_id": city_id}, {"user_id": 1}
        ).sort("arrived_at", -1).to_list(scan)
        return [d["user_id"] for d in docs]

    # ALL / RECENTLY_JOINED
    docs = await db.alexander_identities.find({}, {"user_id": 1}) \
        .sort("created_at", -1).to_list(scan)
    return [d["user_id"] for d in docs]


async def _search_matches(term: str) -> list[str]:
    """Public attributes only — never email, phone or real-world name."""
    pattern = {"$regex": re.escape(term.strip()[:60]), "$options": "i"}
    identities = await db.alexander_identities.find(
        {"alexander_id": pattern}, {"user_id": 1}
    ).to_list(config.CITIZEN_SCAN_LIMIT)
    profiles = await db.citizen_profiles.find(
        {"$or": [{"digital_title": pattern}, {"bio": pattern}]}, {"user_id": 1}
    ).to_list(config.CITIZEN_SCAN_LIMIT)
    return [d["user_id"] for d in identities] + [d["user_id"] for d in profiles]


async def _city_user_ids(city_identifier: str) -> tuple[dict | None, list[str]]:
    city = await db.cities.find_one({"$or": [
        {"_id": city_identifier}, {"code": city_identifier},
        {"city_code": city_identifier.upper()},
    ]})
    if not city:
        return None, []
    docs = await db.citizen_world.find(
        {"current_city_id": city["_id"]}, {"user_id": 1}
    ).sort("arrived_at", -1).to_list(config.CITIZEN_SCAN_LIMIT)
    return city, [d["user_id"] for d in docs]


async def directory(viewer_user_id: str, *, q: str | None = None, city: str | None = None,
                    title: str | None = None, category: str = "ALL", page: int = 1,
                    page_size: int = config.CITIZEN_PAGE_SIZE) -> dict:
    page_size = max(1, min(page_size, config.CITIZEN_PAGE_MAX_SIZE))
    page = max(1, page)
    category = (category or "ALL").upper()
    if category not in DIRECTORY_CATEGORIES:
        category = "ALL"

    candidates = await _candidates(category, viewer_user_id)

    if q:
        matches = await _search_matches(q)
        if category == "ALL":
            candidates = matches
        else:
            allowed = set(matches)
            candidates = [uid for uid in candidates if uid in allowed]

    if city:
        _, city_ids = await _city_user_ids(city)
        allowed = set(city_ids)
        candidates = [uid for uid in candidates if uid in allowed]

    if title:
        pattern = {"$regex": re.escape(title[:40]), "$options": "i"}
        docs = await db.citizen_profiles.find(
            {"digital_title": pattern}, {"user_id": 1}
        ).to_list(config.CITIZEN_SCAN_LIMIT)
        allowed = {d["user_id"] for d in docs}
        candidates = [uid for uid in candidates if uid in allowed]

    active = await _active_user_ids(candidates[:config.CITIZEN_SCAN_LIMIT]) if candidates else set()
    candidates = [uid for uid in candidates if uid in active]

    visible = await _filter_visible(candidates, viewer_user_id)
    total = len(visible)
    start = (page - 1) * page_size
    window = visible[start:start + page_size]

    items = []
    for user_id in window:
        entry = await card(user_id, viewer_user_id)
        if entry:
            items.append(entry)

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": start + page_size < total,
        "category": category,
        "categories": DIRECTORY_CATEGORIES,
    }


async def nearby(viewer_user_id: str, *, city: str | None = None,
                 limit: int = config.NEARBY_CITIZEN_LIMIT) -> dict:
    """Citizens in the same digital-world city. Never physical-world location."""
    if city:
        city_doc, user_ids = await _city_user_ids(city)
    else:
        world = await _world_state(viewer_user_id)
        city_id = world.get("current_city_id")
        city_doc, user_ids = (None, [])
        if city_id:
            city_doc, user_ids = await _city_user_ids(city_id)

    if not city_doc:
        return {"city": None, "citizen_count": 0, "items": []}

    active = await _active_user_ids(user_ids[:config.CITIZEN_SCAN_LIMIT]) if user_ids else set()
    visible = await _filter_visible([uid for uid in user_ids if uid in active], viewer_user_id)

    items = []
    for user_id in visible:
        entry = await card(user_id, viewer_user_id)
        # Only citizens whose location is visible appear in a location panel.
        if entry and entry.get("location"):
            items.append(entry)
        if len(items) >= limit:
            break

    country = await db.countries.find_one({"_id": city_doc.get("country_id")}, {"name": 1})
    return {
        "city": {"city_id": city_doc["_id"], "name": city_doc.get("name"),
                 "code": city_doc.get("code"), "country": (country or {}).get("name")},
        "citizen_count": await db.citizen_world.count_documents(
            {"current_city_id": city_doc["_id"]}),
        "items": items,
    }


async def discover(viewer_user_id: str, *, section_size: int = 6) -> dict:
    """Curated discovery sections — not a recommendation engine."""
    async def section(category: str) -> list[dict]:
        result = await directory(viewer_user_id, category=category, page=1,
                                 page_size=section_size)
        return result["items"]

    nearby_panel = await nearby(viewer_user_id, limit=section_size)
    sections = {
        "nearby": nearby_panel["items"],
        "recently_joined": await section("RECENTLY_JOINED"),
        "recently_active": await section("RECENTLY_ACTIVE"),
        "explorers": await section("EXPLORERS"),
        "collectors": await section("COLLECTORS"),
        "popular": await section("POPULAR"),
    }
    if config.FEATURE_FLAGS.get("PORTFOLIO_RANKING_ENABLED"):
        sections["property_owners"] = await section("PROPERTY_OWNERS")
    return {
        "city": nearby_panel["city"],
        "citizen_count": nearby_panel["citizen_count"],
        "sections": sections,
        "disclaimer": config.SOCIAL_DISCLAIMER,
    }


async def citizens_in_city(city_identifier: str, viewer_user_id: str,
                           limit: int = config.NEARBY_CITIZEN_LIMIT) -> dict:
    return await nearby(viewer_user_id, city=city_identifier, limit=limit)


async def cards_for(user_ids: list[str], viewer_user_id: str, *,
                    limit: int = 50) -> list[dict]:
    """Relationship lists: blocked citizens are always filtered out."""
    blocked = await social_service.blocked_user_ids(viewer_user_id)
    items = []
    for user_id in user_ids:
        if user_id in blocked:
            continue
        entry = await card(user_id, viewer_user_id)
        if entry:
            items.append(entry)
        if len(items) >= limit:
            break
    return items
