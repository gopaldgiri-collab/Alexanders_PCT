"""Public, unauthenticated read models for SEO and social sharing.

Privacy rules (non-negotiable):
- Aggregates only. No individual real member is ever listed, named or linked here.
- Counts below PUBLIC_MIN_COUNT are shown as a bucket, never an exact small number.
- Only PUBLIC, live experiences are shareable; host and participant identities are omitted.
- Share pages return static Open Graph HTML for link previews, then redirect to the app.
"""
import html
from datetime import datetime

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from .. import config
from ..db import db
from ..errors import ApiError
from ..models import utcnow_iso
from ..models import InviteVisitorRequest
from ..security import rate_limit
from ..services import citizen_service, daily_service, invite_service, location_service, profile_service

router = APIRouter(prefix="/public", tags=["public"])

PUBLIC_MIN_COUNT = 10
_U = "https://images.unsplash.com/{}?crop=entropy&cs=srgb&fm=jpg&q=80&w=1200"
CITY_IMAGES = {
    "BOM": _U.format("photo-1653299311171-31939b3b84b0"),
    "PNQ": _U.format("photo-1716396635935-b7ba3d91a1cb"),
    "DXB": _U.format("photo-1652707228067-25672fa0b082"),
    "LON": "https://images.pexels.com/photos/10288942/pexels-photo-10288942.jpeg?auto=compress&w=1200",
}
DEFAULT_IMAGE = _U.format("photo-1582298538104-fe2e74c27f59")

# Curated interest hubs — only broad interests with genuine, useful content.
PUBLIC_INTERESTS = {
    "cricket": "Cricket", "football": "Football", "travel": "Travel", "coffee": "Coffee",
    "books": "Books", "movies": "Movies", "music": "Music", "photography": "Photography",
    "food": "Food", "fitness": "Fitness", "gaming": "Gaming", "running": "Running",
}


def _bucket(count: int) -> dict:
    if count >= PUBLIC_MIN_COUNT:
        return {"count": count, "label": f"{count}+ members"}
    return {"count": None, "label": "A growing community"}


async def _discoverable_profiles() -> list[dict]:
    """Profiles of active, onboarded, discoverable, public, non-demo members (general fields)."""
    users = {u["_id"] for u in await db.users.find(
        {"status": "ACTIVE", "onboarding_status": "COMPLETED", "is_demo": {"$ne": True}},
        {"_id": 1}).to_list(5000)}
    hidden = {s["user_id"] for s in await db.settings.find(
        {"$or": [{"discoverable": False}, {"profile_visibility": "PRIVATE"},
                 {"profile_public": False}]}, {"user_id": 1}).to_list(5000)}
    no_location = {s["user_id"] for s in await db.settings.find(
        {"show_location": False}, {"user_id": 1}).to_list(5000)}
    docs = await db.citizen_profiles.find(
        {"user_id": {"$in": list(users - hidden)}},
        {"user_id": 1, "home_city": 1, "home_country": 1, "home_region": 1, "interests": 1,
         "looking_for": 1}).to_list(5000)
    for d in docs:
        d["location_visible"] = d["user_id"] not in no_location
    return docs


def _top_interests(profiles: list[dict], limit: int = 10) -> list[dict]:
    counts: dict = {}
    for p in profiles:
        for i in p.get("interests") or []:
            counts[i] = counts.get(i, 0) + 1
    ranked = sorted(counts.items(), key=lambda x: -x[1])[:limit]
    return [{"interest": k, "category": config.INTEREST_CATEGORY_OF.get(k.lower())}
            for k, _ in ranked]


def _experience_view(doc: dict, city_name: str | None = None) -> dict:
    cat = config.EXPERIENCE_CATEGORIES.get(doc.get("category"), {})
    return {
        "experience_id": doc["_id"], "title": doc.get("title"), "category": doc.get("category"),
        "category_label": cat.get("label"), "description": (doc.get("description") or "")[:300],
        "city": city_name or doc.get("city_name"), "place": doc.get("place_name"),
        "starts_at": doc.get("starts_at"), "duration_minutes": doc.get("duration_minutes"),
        "capacity": doc.get("capacity"), "participant_count": doc.get("participant_count", 0),
        "status": doc.get("status"), "looking_for_company": doc.get("looking_for_company"),
    }


async def _public_experiences(query: dict, limit: int = 6) -> list[dict]:
    now = utcnow_iso()
    base = {"visibility": "PUBLIC", "status": {"$in": ["OPEN", "FULL"]},
            "$or": [{"starts_at": None}, {"starts_at": {"$gte": now}}], **query}
    docs = await db.experiences.find(base).sort("starts_at", 1).to_list(limit)
    city_names = {c["_id"]: c.get("name") for c in await db.cities.find(
        {"_id": {"$in": [d.get("city_id") for d in docs if d.get("city_id")]}},
        {"name": 1}).to_list(50)}
    return [_experience_view(d, city_names.get(d.get("city_id"))) for d in docs]


async def _world_city(code: str) -> dict | None:
    return await db.cities.find_one({"city_code": code}, {"name": 1, "tagline": 1,
                                                          "description": 1, "city_code": 1})


@router.get("/daily-question")
async def public_daily_question():
    return daily_service.public_question()


@router.get("/cities")
async def public_cities():
    profiles = await _discoverable_profiles()
    out = []
    for slug, hub in config.PUBLIC_CITY_HUBS.items():
        here = [p for p in profiles if p["location_visible"] and
                (location_service.resolve_city(p.get("home_city")) or {}).get("city") == hub["name"]]
        out.append({"slug": slug, **hub, "members": _bucket(len(here)),
                    "image_url": CITY_IMAGES.get(hub["world_code"], DEFAULT_IMAGE)})
    return {"cities": out}


@router.get("/city/{slug}")
async def public_city(slug: str):
    hub = config.PUBLIC_CITY_HUBS.get(slug.lower())
    if not hub:
        raise ApiError(404, "LOCATION_NOT_FOUND", "This city page is not available.")
    profiles = await _discoverable_profiles()
    here = [p for p in profiles if p["location_visible"] and
            (location_service.resolve_city(p.get("home_city")) or {}).get("city") == hub["name"]]
    dating_ids = {d["user_id"] for d in await db.dating_profiles.find(
        {"enabled": True, "visibility": "DATING_MEMBERS",
         "user_id": {"$in": [p["user_id"] for p in here]}}, {"user_id": 1}).to_list(5000)}
    world = await _world_city(hub["world_code"])
    places = await db.places.find({"city_id": (world or {}).get("_id")},
                                  {"name": 1, "place_type": 1}).to_list(12) if world else []
    intents: dict = {}
    for p in here:
        for x in p.get("looking_for") or []:
            intents[x] = intents.get(x, 0) + 1
    return {
        "slug": slug.lower(), **hub,
        "image_url": CITY_IMAGES.get(hub["world_code"], DEFAULT_IMAGE),
        "tagline": (world or {}).get("tagline") or (world or {}).get("description"),
        "members": _bucket(len(here)),
        "dating_members": _bucket(len(dating_ids)),
        "popular_interests": _top_interests(here) if len(here) >= PUBLIC_MIN_COUNT else [],
        "looking_for": [{"value": k, "label": config.LOOKING_FOR_OPTIONS.get(k, k)}
                        for k, _ in sorted(intents.items(), key=lambda x: -x[1])]
        if len(here) >= PUBLIC_MIN_COUNT else [],
        "experiences": await _public_experiences({"city_id": world["_id"]}) if world else [],
        "places": [{"name": p.get("name"), "type": p.get("place_type")} for p in places],
        "world_city_id": (world or {}).get("_id"),
        "privacy_note": "Only community-level information is shown. Individual profiles are "
                        "never listed on public pages.",
    }


@router.get("/interest/{slug}")
async def public_interest(slug: str):
    name = PUBLIC_INTERESTS.get(slug.lower())
    if not name:
        raise ApiError(404, "NOT_FOUND", "This interest page is not available.")
    category = config.INTEREST_CATEGORY_OF.get(name.lower())
    related = [i for i in config.INTEREST_CATALOG.get(category, []) if i != name][:10]
    profiles = await _discoverable_profiles()
    fans = [p for p in profiles if name.lower() in {i.lower() for i in p.get("interests") or []}]
    groups = [k for k, g in config.EXPERIENCE_DISCOVERY_GROUPS.items()
              if name in g["interests"]]
    categories = sorted({c for k in groups for c in config.EXPERIENCE_DISCOVERY_GROUPS[k]["categories"]})
    return {
        "slug": slug.lower(), "name": name, "category": category, "related": related,
        "members": _bucket(len(fans)),
        "experiences": await _public_experiences(
            {"$and": [{"$or": [{"interests": name}, {"category": {"$in": categories}}]}]})
        if categories or name else [],
        "cities": [{"slug": s, "name": h["name"]} for s, h in config.PUBLIC_CITY_HUBS.items()],
    }


@router.get("/experience/{experience_id}")
async def public_experience(experience_id: str):
    doc = await db.experiences.find_one({"_id": experience_id})
    if not doc or doc.get("visibility") != "PUBLIC" or doc.get("status") in ("REMOVED", "CANCELLED") \
            or doc.get("moderation_status") == "REMOVED":
        raise ApiError(404, "EXPERIENCE_NOT_FOUND", "This experience is not public.")
    city = await db.cities.find_one({"_id": doc.get("city_id")}, {"name": 1}) \
        if doc.get("city_id") else None
    view = _experience_view(doc, (city or {}).get("name"))
    host = await _public_inviter(doc["host_user_id"]) if doc.get("host_user_id") else None
    view["host"] = host  # public Alexander identity only, when the host's profile is public
    return view


# ---------------------------------------------------------------------------
# Open Graph share pages (crawlers don't run JavaScript)
# ---------------------------------------------------------------------------

def _share_html(request: Request, *, title: str, description: str, image: str, path: str) -> HTMLResponse:
    origin = f"{request.headers.get('x-forwarded-proto', request.url.scheme)}://" \
             f"{request.headers.get('x-forwarded-host', request.headers.get('host', ''))}"
    t, d, i, u = (html.escape(x or "", quote=True) for x in (title, description, image, origin + path))
    body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{t}</title><meta name="description" content="{d}">
<meta property="og:site_name" content="Alexanders.life"><meta property="og:type" content="website">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">
<meta property="og:image" content="{i}"><meta property="og:url" content="{u}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{i}">
<link rel="canonical" href="{u}"><meta http-equiv="refresh" content="0; url={html.escape(path, quote=True)}">
</head><body><p><a href="{html.escape(path, quote=True)}">{t}</a></p></body></html>"""
    return HTMLResponse(body)


@router.get("/share/experience/{experience_id}", response_class=HTMLResponse)
async def share_experience(experience_id: str, request: Request):
    e = await public_experience(experience_id)
    when = ""
    if e.get("starts_at"):
        try:
            when = datetime.fromisoformat(e["starts_at"].replace("Z", "+00:00")).strftime(" · %a %d %b")
        except ValueError:
            when = ""
    title = f"{e['title']}{' — ' + e['city'] if e.get('city') else ''} | Alexanders.life"
    desc = f"{e.get('category_label') or 'Experience'}{when}. Join on Alexanders.life — meet people, do something together."
    code = None
    if e.get("city"):
        hub = next((h for h in config.PUBLIC_CITY_HUBS.values() if h["name"] == e["city"]), None)
        code = (hub or {}).get("world_code")
    return _share_html(request, title=title, description=desc,
                       image=CITY_IMAGES.get(code, DEFAULT_IMAGE), path=f"/e/{experience_id}")


@router.get("/share/city/{slug}", response_class=HTMLResponse)
async def share_city(slug: str, request: Request):
    hub = config.PUBLIC_CITY_HUBS.get(slug.lower())
    if not hub:
        raise ApiError(404, "LOCATION_NOT_FOUND", "This city page is not available.")
    return _share_html(request, title=f"People & Experiences in {hub['name']} | Alexanders.life",
                       description=f"Meet people, make friends, date and discover experiences in {hub['name']}.",
                       image=CITY_IMAGES.get(hub["world_code"], DEFAULT_IMAGE), path=f"/people/{slug.lower()}")


@router.get("/share/interest/{slug}", response_class=HTMLResponse)
async def share_interest(slug: str, request: Request):
    name = PUBLIC_INTERESTS.get(slug.lower())
    if not name:
        raise ApiError(404, "NOT_FOUND", "This interest page is not available.")
    return _share_html(request, title=f"{name} Lovers on Alexanders.life",
                       description=f"Meet people who love {name.lower()} — friends, activity partners and more.",
                       image=DEFAULT_IMAGE, path=f"/interests/{slug.lower()}")


# ---------------------------------------------------------------------------
# Personal invites (public side). No private data; counts only for the owner.
# ---------------------------------------------------------------------------

async def _public_inviter(user_id: str) -> dict | None:
    """Inviter's Alexander identity only if their profile is public and active."""
    user = await db.users.find_one({"_id": user_id}, {"status": 1, "onboarding_status": 1, "is_demo": 1})
    if not user or user.get("status") != "ACTIVE" or user.get("onboarding_status") != "COMPLETED" \
            or user.get("is_demo"):
        return None
    settings = await citizen_service.read_settings(user_id)
    if citizen_service.effective_visibility(settings) != "PUBLIC":
        return None
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    return {"alexander_id": identity["alexander_id"]} if identity else None


@router.get("/invites/{code}")
async def public_invite(code: str):
    invite = await invite_service.find(code)
    if not invite:
        return {"valid": False}
    return {"valid": True, "code": invite["code"], "inviter": await _public_inviter(invite["user_id"])}


@router.post("/invites/{code}/open")
async def invite_opened(code: str, payload: InviteVisitorRequest, request: Request):
    rate_limit(f"invite-open:{request.client.host if request.client else 'x'}", limit=60, window_seconds=600)
    return {"ok": await invite_service.track_visitor_event(code, "OPENED", payload.visitor)}


@router.post("/invites/{code}/signup-started")
async def invite_signup_started(code: str, payload: InviteVisitorRequest, request: Request):
    rate_limit(f"invite-start:{request.client.host if request.client else 'x'}", limit=60, window_seconds=600)
    return {"ok": await invite_service.track_visitor_event(code, "SIGNUP_STARTED", payload.visitor)}


# ---------------------------------------------------------------------------
# Profile share preview — only for PUBLIC profiles, never indexed, no dating data.
# ---------------------------------------------------------------------------

async def _shareable_profile(alexander_id: str) -> dict | None:
    identity = await db.alexander_identities.find_one({"alexander_id": alexander_id})
    if not identity or identity.get("is_demo"):
        return None
    user_id = identity["user_id"]
    user = await db.users.find_one({"_id": user_id}, {"status": 1})
    if not user or user.get("status") != "ACTIVE":
        return None
    settings = await citizen_service.read_settings(user_id)
    if citizen_service.effective_visibility(settings) != "PUBLIC" or not settings.discoverable:
        return None
    profile = await profile_service.raw_profile(user_id)
    photos = await profile_service.visible_photos(user_id, None)
    avatar = await db.avatars.find_one({"user_id": user_id}, {"image_url": 1})
    return {
        "alexander_id": identity["alexander_id"],
        "headline": profile.get("headline"),
        "interests": (profile.get("interests") or [])[:6],
        "photo": photos[0] if photos else (avatar or {}).get("image_url"),
    }


@router.get("/profile/{alexander_id}")
async def public_profile_preview(alexander_id: str):
    p = await _shareable_profile(alexander_id)
    if not p:
        raise ApiError(404, "PROFILE_NOT_SHAREABLE", "This profile isn't public.")
    return p


@router.get("/share/profile/{alexander_id}", response_class=HTMLResponse)
async def share_profile(alexander_id: str, request: Request):
    p = await _shareable_profile(alexander_id)
    if not p:
        raise ApiError(404, "PROFILE_NOT_SHAREABLE", "This profile isn't public.")
    origin = f"{request.headers.get('x-forwarded-proto', request.url.scheme)}://" \
             f"{request.headers.get('x-forwarded-host', request.headers.get('host', ''))}"
    image = p["photo"] or DEFAULT_IMAGE
    if image.startswith("/"):
        image = origin + image
    desc = (p["headline"] or "Meet me on Alexanders.life")
    if p["interests"]:
        desc += " · Into " + ", ".join(p["interests"][:5])
    resp = _share_html(request, title=f"{p['alexander_id']} on Alexanders.life", description=desc,
                       image=image, path=f"/person/{p['alexander_id']}")
    body = resp.body.decode().replace("<meta charset=\"utf-8\">",
                                      "<meta charset=\"utf-8\"><meta name=\"robots\" content=\"noindex, nofollow\">", 1)
    return HTMLResponse(body, headers={"X-Robots-Tag": "noindex, nofollow"})
