"""People discovery — the heart of Alexanders.life.

Candidate pool -> privacy & block filtering (Phase 5 rules, reused) -> mode
filters (DATE / CONNECT / DISCOVER) -> user filters -> transparent scoring
(`matching_service`) -> people cards. Nothing private leaves the backend.
"""
import re

from .. import config
from ..db import db
from ..models import ProfileVisibility, utcnow_iso
from . import (
    citizen_service, dating_service, location_service, matching_service, profile_service,
    social_service,
)

MODES = ["ALL", "DATE", "CONNECT", "DISCOVER"]
CONNECT_INTENTS = {"FRIENDSHIP", "NETWORKING", "ACTIVITIES", "MEETING_PEOPLE", "TRAVEL",
                   "SPORTS", "STUDY", "CREATIVE", "GAMING", "EVENTS"}
ACTIVITY_INTENTS = {"ACTIVITIES", "SPORTS", "EVENTS", "GAMING", "CREATIVE", "STUDY"}
DISTANCE_OPTIONS = ["ANYWHERE", "SAME_COUNTRY", "SAME_CITY", "NEARBY",
                    "WITHIN_25", "WITHIN_50", "WITHIN_100"]
NEARBY_KM = 50


def approx_km(viewer, target) -> float | None:
    """City-centre to city-centre distance; None if either location is hidden/unknown."""
    if not target.location_visible:
        return None
    return location_service.distance_km(viewer.geo, target.geo)


def _same_city(viewer, target) -> bool:
    same_home = target.location_visible and viewer.home_city and \
        viewer.home_city == target.home_city
    same_world = viewer.world_city_id and viewer.world_city_id == target.world_city_id
    return bool(same_home or same_world)


def _country(ctx) -> str | None:
    c = location_service.canonical_country(ctx.home_country)
    return c.lower() if c else None


# ---------------------------------------------------------------------------
# Candidate pool
# ---------------------------------------------------------------------------

async def _pool(viewer_user_id: str) -> list[str]:
    docs = await db.users.find(
        {"status": "ACTIVE", "onboarding_status": "COMPLETED", "_id": {"$ne": viewer_user_id}},
        {"_id": 1},
    ).sort("created_at", -1).to_list(config.CITIZEN_SCAN_LIMIT)
    ids = [d["_id"] for d in docs]
    visible = await citizen_service._filter_visible(ids, viewer_user_id)
    passed = await dating_service.passed_ids(viewer_user_id)
    return [uid for uid in visible if uid not in passed]


async def _contexts(user_ids: list[str]) -> dict:
    out = {}
    for uid in user_ids:
        out[uid] = await matching_service.load_context(uid)
    return out


# ---------------------------------------------------------------------------
# People card — people are the visual focus, never money
# ---------------------------------------------------------------------------

async def person_card(target_user_id: str, viewer: matching_service.PersonContext,
                      target: matching_service.PersonContext | None = None,
                      mode: str = "ALL") -> dict | None:
    viewer_user_id = viewer.user_id
    settings = await citizen_service.read_settings(target_user_id)
    visibility = await citizen_service.viewer_visibility(target_user_id, viewer_user_id, settings)
    identity = await db.alexander_identities.find_one({"user_id": target_user_id},
                                                      {"alexander_id": 1, "created_at": 1, "is_demo": 1})
    if not identity:
        return None
    avatar = await db.avatars.find_one({"user_id": target_user_id}, {"image_url": 1})
    target = target or await matching_service.load_context(target_user_id, identity=identity)
    card = {
        "alexander_id": identity["alexander_id"],
        "avatar_url": (avatar or {}).get("image_url"),
        "is_demo": bool(identity.get("is_demo")),
        "visibility": visibility,
        "relationship": await social_service.relationship_state(viewer_user_id, target_user_id),
        "dating_state": await dating_service.dating_state(viewer_user_id, target_user_id),
    }
    if visibility == ProfileVisibility.PRIVATE.value:
        card.update({"private": True, "headline": "Private profile"})
        return card
    fields = await profile_service.visible_people_fields(
        target_user_id, viewer_user_id, settings, target.profile)
    if settings.show_online_status:
        card["presence"] = citizen_service.presence_status(target.last_seen_at)
    if visibility == ProfileVisibility.LIMITED.value:
        card.update({"limited": True, "headline": fields.get("headline")})
        return card
    intro = fields.get("intro") or ""
    card.update({
        "headline": fields.get("headline"),
        "intro": intro[:180] + ("…" if len(intro) > 180 else ""),
        "age": fields.get("age"),
        "location": fields.get("location"),
        "interests": (fields.get("interests") or [])[:6],
        "looking_for": fields.get("looking_for") or [],
        "looking_for_labels": fields.get("looking_for_labels") or [],
        "occupation": fields.get("occupation"),
        "lifestyle_tags": (fields.get("lifestyle_tags") or [])[:3],
        "verified": await profile_service.public_verified(target_user_id),
    })
    dating = await dating_service.visible_dating(target_user_id, viewer_user_id)
    if dating:
        card["dating"] = {"intent": dating.get("intent"), "intent_label": dating.get("intent_label")}
    card["compatibility"] = matching_service.compare(viewer, target, mode)
    card["distance_band"] = location_service.distance_band(approx_km(viewer, target))
    if fields.get("prompts"):
        card["prompt"] = fields["prompts"][0]
    return card


async def cards_for_ids(user_ids: list[str], viewer_user_id: str, mode: str = "ALL") -> list[dict]:
    viewer = await matching_service.load_context(viewer_user_id)
    blocked = await social_service.blocked_user_ids(viewer_user_id)
    out = []
    for uid in user_ids:
        if uid in blocked:
            continue
        card = await person_card(uid, viewer, mode=mode)
        if card:
            out.append(card)
    return out


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

def _contains(haystack: str | None, needle: str | None) -> bool:
    return bool(haystack) and bool(needle) and needle.strip().lower() in haystack.lower()


def _split(value: str | None) -> set[str]:
    if not value:
        return set()
    return {v.strip().lower() for v in re.split(r"[,|]", value) if v.strip()}


def _passes_mode(viewer, target, mode: str) -> bool:
    if mode == "DATE":
        connected = target.user_id in viewer.connections
        return matching_service.dating_compatible(viewer, target, connected)
    if mode == "CONNECT":
        return not target.looking_for or bool(target.looking_for & CONNECT_INTENTS)
    return True


def _passes_filters(viewer, target, f: dict) -> bool:
    p = target.profile
    looking = _split(f.get("looking_for"))
    if looking and not ({x.lower() for x in target.looking_for} & looking):
        return False
    if f.get("age_min") or f.get("age_max"):
        if target.age is None or not target.age_visible:
            return False
        if f.get("age_min") and target.age < f["age_min"]:
            return False
        if f.get("age_max") and target.age > f["age_max"]:
            return False
    if f.get("location"):
        if not target.location_visible or not (
                _contains(p.get("home_city"), f["location"]) or
                _contains(p.get("home_country"), f["location"])):
            return False
    distance = f.get("distance") or "ANYWHERE"
    if distance == "SAME_CITY" and not _same_city(viewer, target):
        return False
    if distance == "SAME_COUNTRY":
        if not (target.location_visible and _country(viewer) and
                _country(viewer) == _country(target)):
            return False
    if distance == "NEARBY" or distance.startswith("WITHIN_"):
        limit_km = NEARBY_KM if distance == "NEARBY" else int(distance.split("_")[1])
        km = approx_km(viewer, target)
        if not (_same_city(viewer, target) or (km is not None and km <= limit_km)):
            return False
    if f.get("country"):
        wanted = (location_service.canonical_country(f["country"]) or "").lower()
        if not (target.location_visible and _country(target) == wanted):
            return False
    if f.get("region"):
        if not (target.location_visible and target.region and
                target.region == f["region"].strip().lower()):
            return False
    if f.get("city"):
        entry = location_service.resolve_city(f["city"])
        wanted = (entry["city"] if entry else f["city"]).strip().lower()
        target_city = ((target.geo or {}).get("city") or target.home_city or "").lower()
        if not (target.location_visible and target_city == wanted):
            return False
    if f.get("destination"):
        term = f["destination"].strip().lower()
        wants = any(term in w for w in target.want_to_visit)
        local = target.location_visible and target.home_city and term in target.home_city
        if not (wants or local):
            return False
    for key, attr in (("interests", "interests"), ("lifestyle", "lifestyle"),
                      ("languages", "languages")):
        wanted = _split(f.get(key))
        if wanted and not (getattr(target, attr) & wanted):
            return False
    if f.get("intent"):
        if not target.dating or target.dating.get("intent") != f["intent"]:
            return False
    if f.get("travel") and not any(_contains(t, f["travel"]) for t in target.travel):
        return False
    if f.get("career") and not _contains(p.get("occupation"), f["career"]):
        return False
    if f.get("education") and not _contains(p.get("education"), f["education"]):
        return False
    if f.get("q"):
        term = f["q"]
        if not (_contains(target.alexander_id, term) or _contains(p.get("digital_title"), term)
                or _contains(p.get("bio"), term)):
            return False
    return True


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------

async def _ranked(viewer_user_id: str, mode: str, filters: dict | None = None):
    viewer = await matching_service.load_context(viewer_user_id)
    ids = await _pool(viewer_user_id)
    contexts = await _contexts(ids)
    ranked = []
    for uid in ids:
        target = contexts[uid]
        if not _passes_mode(viewer, target, mode):
            continue
        if filters and not _passes_filters(viewer, target, filters):
            continue
        comparison = matching_service.compare(viewer, target, mode)
        ranked.append((comparison["score"], uid))
    ranked.sort(key=lambda x: contexts[x[1]].last_seen_at or "", reverse=True)
    ranked.sort(key=lambda x: -x[0])  # stable: score first, most recently active next
    return viewer, contexts, ranked


async def people(viewer_user_id: str, *, mode: str = "ALL", filters: dict | None = None,
                 page: int = 1, page_size: int = config.DISCOVERY_PAGE_SIZE) -> dict:
    mode = mode if mode in MODES else "ALL"
    page = max(1, page)
    page_size = max(1, min(page_size, 30))
    viewer, contexts, ranked = await _ranked(viewer_user_id, mode, filters)
    start = (page - 1) * page_size
    window = ranked[start:start + page_size]
    items = []
    for _, uid in window:
        card = await person_card(uid, viewer, contexts[uid], mode)
        if card:
            items.append(card)
    dating_ready = bool(viewer.dating)
    return {"items": items, "page": page, "page_size": page_size, "total": len(ranked),
            "has_more": start + page_size < len(ranked), "mode": mode,
            "viewer_dating_enabled": dating_ready,
            "viewer_age_confirmed": viewer.age is not None}


async def sections(viewer_user_id: str, *, mode: str = "ALL",
                   size: int = config.DISCOVERY_SECTION_SIZE) -> dict:
    """Recommended · New · Nearby · Similar interests · People you may know."""
    mode = mode if mode in MODES else "ALL"
    viewer, contexts, ranked = await _ranked(viewer_user_id, mode)

    async def build(uids):
        out = []
        for uid in uids[:size]:
            card = await person_card(uid, viewer, contexts[uid], mode)
            if card:
                out.append(card)
        return out

    eligible = [uid for _, uid in ranked]
    recommended = [uid for score, uid in ranked if score > 0] or eligible
    card_cache: dict = {}

    async def build_cached(uids):
        out = []
        for uid in uids:
            if len(out) >= size:
                break
            if uid not in card_cache:
                card_cache[uid] = await person_card(uid, viewer, contexts[uid], mode)
            if card_cache[uid]:
                out.append(card_cache[uid])
        return out

    def shared_in(group: str):
        items = {i.lower() for i in config.INTEREST_CATALOG.get(group, [])}
        mine = viewer.interests & items
        return sorted([u for u in eligible if mine & contexts[u].interests],
                      key=lambda u: -len(mine & contexts[u].interests))

    new_people = sorted(eligible, key=lambda u: (contexts[u].last_seen_at or "",
                                                 contexts[u].joined_at or ""), reverse=True)
    nearby = sorted([u for u in eligible if _same_city(viewer, contexts[u]) or (
        (approx_km(viewer, contexts[u]) or 10 ** 6) <= NEARBY_KM)],
        key=lambda u: approx_km(viewer, contexts[u]) or 0)
    similar = sorted([u for u in eligible if viewer.interests & contexts[u].interests],
                     key=lambda u: -len(viewer.interests & contexts[u].interests))
    may_know = sorted([u for u in eligible if viewer.connections & contexts[u].connections
                       and u not in viewer.connections],
                      key=lambda u: -len(viewer.connections & contexts[u].connections))
    return {
        "mode": mode,
        "total": len(eligible),
        "viewer_dating_enabled": bool(viewer.dating),
        "viewer_age_confirmed": viewer.age is not None,
        "sections": {
            "recommended": await build(recommended),
            "new_people": await build(new_people),
            "nearby": await build(nearby),
            "similar_interests": await build(similar),
            "people_you_may_know": await build(may_know),
            # "People like you" — each based on a real, visible signal.
            "same_movies": await build_cached(shared_in("Movies")),
            "same_books": await build_cached(shared_in("Books")),
            "same_sports": await build_cached(shared_in("Sports")),
            "want_to_travel": await build_cached([u for u in eligible if "TRAVEL" in contexts[u].looking_for or (
                contexts[u].want_to_visit and viewer.want_to_visit & contexts[u].want_to_visit)]),
            "friendship": await build_cached([u for u in eligible if "FRIENDSHIP" in contexts[u].looking_for]),
            "activity_partners": await build_cached([u for u in eligible if ACTIVITY_INTENTS & contexts[u].looking_for]),
            "exploring_your_city": await build_cached([u for u in eligible if viewer.world_city_id and
                                                       contexts[u].world_city_id == viewer.world_city_id]),
            "been_where_you_want": await build_cached([u for u in eligible if viewer.want_to_visit & contexts[u].places_visited]),
            "similar_answers": await build_cached(sorted(
                [u for u in eligible if any(contexts[u].answers.get(k) == a for k, a in viewer.answers.items())],
                key=lambda u: -sum(contexts[u].answers.get(k) == a for k, a in viewer.answers.items()))),
        },
        "method": "Recommendations use shared interests, intentions, broad location, "
                  "age preferences, lifestyle, languages and mutual connections.",
    }


async def recommended(viewer_user_id: str, mode: str = "ALL", limit: int = 8) -> list[dict]:
    result = await people(viewer_user_id, mode=mode, page=1, page_size=limit)
    return result["items"]


async def nearby(viewer_user_id: str, limit: int = 12) -> dict:
    result = await sections(viewer_user_id, size=limit)
    viewer_profile = await profile_service.raw_profile(viewer_user_id)
    return {"items": result["sections"]["nearby"],
            "home_city": viewer_profile.get("home_city"),
            "note": "Only broad, city-level location is ever used — never precise location."}


# ---------------------------------------------------------------------------
# Social world — cities as places where people meet
# ---------------------------------------------------------------------------

async def world_social(viewer_user_id: str | None = None, limit: int = 12) -> dict:
    presence = {d["_id"]: d["count"] async for d in db.citizen_world.aggregate([
        {"$match": {"current_city_id": {"$ne": None}}},
        {"$group": {"_id": "$current_city_id", "count": {"$sum": 1}}},
    ])}
    experiences = {d["_id"]: d["count"] async for d in db.experiences.aggregate([
        {"$match": {"status": {"$in": ["OPEN", "FULL"]}, "visibility": "PUBLIC",
                    "city_id": {"$ne": None}}},
        {"$group": {"_id": "$city_id", "count": {"$sum": 1}}},
    ])}
    cities = await db.cities.find({"status": {"$ne": "ARCHIVED"}}).to_list(200)
    countries = {c["_id"]: c.get("name") for c in await db.countries.find({}, {"name": 1})
                 .to_list(200)}
    items = []
    for city in cities:
        media = city.get("media") or {}
        items.append({
            "city_id": city["_id"], "code": city.get("code"), "city_code": city.get("city_code"),
            "name": city.get("name"),
            "country": countries.get(city.get("country_id")),
            "status": city.get("status"),
            "people_active": presence.get(city["_id"], 0),
            "experiences": experiences.get(city["_id"], 0),
            "image_url": media.get("hero_url") or media.get("image_url") or
            (media.get("gallery") or [None])[0],
            "tagline": city.get("tagline") or city.get("description"),
        })
    items.sort(key=lambda c: (-(c["people_active"] + c["experiences"] * 2), c["name"] or ""))
    my_city = None
    if viewer_user_id:
        world = await db.citizen_world.find_one({"user_id": viewer_user_id}, {"current_city_id": 1})
        my_city = (world or {}).get("current_city_id")
    return {"cities": items[:limit], "current_city_id": my_city,
            "total_people": sum(presence.values())}


# ---------------------------------------------------------------------------
# A city as a place where people live and meet
# ---------------------------------------------------------------------------

async def city_social(viewer_user_id: str, identifier: str) -> dict:
    from ..errors import ApiError
    from . import experience_service
    city = await db.cities.find_one({"$or": [{"_id": identifier}, {"code": identifier.upper()},
                                             {"city_code": identifier.upper()}]})
    if not city:
        raise ApiError(404, "LOCATION_NOT_FOUND", "This city is not available.")
    city_id, city_name = city["_id"], (city.get("name") or "").lower()
    viewer = await matching_service.load_context(viewer_user_id)
    ids = await _pool(viewer_user_id)
    contexts = await _contexts(ids)
    here = [u for u in ids if contexts[u].world_city_id == city_id or (
        contexts[u].location_visible and contexts[u].home_city == city_name)]
    ranked = sorted(here, key=lambda u: -matching_service.compare(viewer, contexts[u])["score"])
    people = []
    for uid in ranked[:8]:
        card = await person_card(uid, viewer, contexts[uid])
        if card:
            people.append(card)
    interest_counts: dict = {}
    for uid in here:
        for i in contexts[uid].interests:
            interest_counts[i] = interest_counts.get(i, 0) + 1
    activities = sorted(interest_counts.items(), key=lambda x: -x[1])[:8]
    now = utcnow_iso()
    experiences = await experience_service._visible(
        {"city_id": city_id, "status": {"$in": ["OPEN", "FULL"]},
         "$or": [{"starts_at": None}, {"starts_at": {"$gte": now}}]}, viewer_user_id, limit=8)
    places = await db.places.find({"city_id": city_id}, {"name": 1, "place_type": 1}) \
        .to_list(12)
    return {
        "city": {"city_id": city_id, "name": city.get("name"), "city_code": city.get("city_code")},
        "people_active": await db.citizen_world.count_documents({"current_city_id": city_id}),
        "people": people,
        "people_total": len(here),
        "experiences": experiences,
        "places": [{"place_id": p["_id"], "name": p.get("name"), "type": p.get("place_type")}
                   for p in places],
        "businesses": await db.businesses.count_documents(
            {"headquarters.city_id": city_id, "status": "ACTIVE"}),
        "popular_activities": [{"interest": k.title(), "people": v} for k, v in activities],
    }
