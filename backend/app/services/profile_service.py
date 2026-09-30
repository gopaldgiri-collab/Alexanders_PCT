"""People-first social identity.

Extends the Phase 5 `CitizenProfile` document in place (no second profile
collection). Private data — date of birth, precise location, email — never
leaves this module; only derived, privacy-checked values are exposed.
"""
import logging
import re
from datetime import date, datetime, timezone

from .. import config
from ..db import db
from ..errors import invalid_request
from ..models import NotificationType, ProfileVisibility, utcnow_iso
from . import audit_service, citizen_service, location_service, notification_service, social_service

logger = logging.getLogger("alexander.people")

LIST_FIELDS = {
    "languages": config.LANGUAGE_OPTIONS,
    "interests": None,             # curated catalog + limited custom entries
    "looking_for": list(config.LOOKING_FOR_OPTIONS.keys()),
    "lifestyle_tags": config.LIFESTYLE_OPTIONS,
    "travel_interests": None,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clean_text(value: str | None, maximum: int) -> str | None:
    if value is None:
        return None
    cleaned = re.sub(r"<[^>]*>", "", value)
    cleaned = re.sub(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:maximum] or None


def clean_list(values, allowed=None, maximum=config.PEOPLE_LIST_MAX,
               item_max=config.PEOPLE_SHORT_TEXT_MAX_LENGTH) -> list[str]:
    out: list[str] = []
    lookup = {a.lower(): a for a in allowed} if allowed else None
    for value in values or []:
        if not isinstance(value, str):
            continue
        item = clean_text(value, item_max)
        if not item:
            continue
        if lookup is not None:
            item = lookup.get(item.lower())
            if not item:
                continue
        if item.lower() not in {o.lower() for o in out}:
            out.append(item)
        if len(out) >= maximum:
            break
    return out


def parse_birth_date(value: str) -> date:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        raise invalid_request("Enter your date of birth as YYYY-MM-DD.")


def age_from(birth_date: str | None) -> int | None:
    if not birth_date:
        return None
    try:
        born = datetime.strptime(birth_date, "%Y-%m-%d").date()
    except ValueError:
        return None
    today = datetime.now(timezone.utc).date()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def location_label(profile: dict) -> str | None:
    parts = [p for p in (profile.get("home_city"), profile.get("home_country")) if p]
    return ", ".join(parts) if parts else None


async def raw_profile(user_id: str) -> dict:
    return await db.citizen_profiles.find_one({"user_id": user_id}) or {"user_id": user_id}


# ---------------------------------------------------------------------------
# Completeness — improves discovery quality and nudges the owner
# ---------------------------------------------------------------------------

COMPLETENESS_ITEMS = [
    ("photo", 15, "Add a profile photo", "/profile?section=photo"),
    ("intro", 10, "Write a short introduction", "/profile?section=about"),
    ("prompts", 5, "Answer at least 2 profile prompts", "/profile?section=prompts"),
    ("interests", 15, "Add at least 3 interests", "/profile?section=interests"),
    ("looking_for", 10, "Tell people what you're looking for", "/profile?section=intent"),
    ("age", 10, "Add your date of birth", "/profile?section=about"),
    ("location", 10, "Add your general location", "/profile?section=about"),
    ("headline", 5, "Add a headline", "/profile?section=about"),
    ("languages", 5, "Add the languages you speak", "/profile?section=about"),
    ("lifestyle", 5, "Describe your lifestyle", "/profile?section=lifestyle"),
    ("personality", 5, "Describe your personality", "/profile?section=lifestyle"),
    ("work", 5, "Add your work or education", "/profile?section=work"),
]


def completeness_from(profile: dict, avatar: dict | None) -> dict:
    done = {
        "photo": (avatar or {}).get("source") == "UPLOAD",
        "intro": bool(profile.get("bio")),
        "interests": len(profile.get("interests") or []) >= 3,
        "looking_for": bool(profile.get("looking_for")),
        "age": bool(profile.get("birth_date")),
        "location": bool(profile.get("home_city") or profile.get("home_country")),
        "headline": bool(profile.get("digital_title")),
        "languages": bool(profile.get("languages")),
        "lifestyle": bool(profile.get("lifestyle_tags")),
        "personality": bool(profile.get("personality")),
        "work": bool(profile.get("occupation") or profile.get("education")),
        "prompts": len([x for x in profile.get("prompts") or [] if x.get("answer")])
        >= config.PROFILE_PROMPTS_MIN,
    }
    percent = sum(weight for key, weight, _, _ in COMPLETENESS_ITEMS if done[key])
    missing = [{"key": key, "label": label, "weight": weight, "path": path}
               for key, weight, label, path in COMPLETENESS_ITEMS if not done[key]]
    return {"percent": percent, "missing": missing, "done": done}


async def completeness(user_id: str) -> dict:
    profile = await raw_profile(user_id)
    avatar = await db.avatars.find_one({"user_id": user_id}, {"source": 1})
    result = completeness_from(profile, avatar)
    if "DATING" in (profile.get("looking_for") or []):
        dating = await db.dating_profiles.find_one({"user_id": user_id}, {"enabled": 1})
        if not (dating or {}).get("enabled"):
            result["missing"].append({"key": "dating", "label": "Set up your dating profile",
                                      "weight": 0, "path": "/profile?section=dating"})
    return result


# ---------------------------------------------------------------------------
# Verification architecture (no provider yet)
# ---------------------------------------------------------------------------

async def verification(user_id: str) -> dict:
    user = await db.users.find_one({"_id": user_id}, {"email_verified": 1, "auth_providers": 1})
    records = {d["kind"]: d for d in await db.verifications.find({"user_id": user_id})
               .to_list(len(config.VERIFICATION_KINDS))}
    states = {}
    for kind in config.VERIFICATION_KINDS:
        status = (records.get(kind) or {}).get("status", "UNVERIFIED")
        if kind == "EMAIL" and user and (user.get("email_verified") or
                                         "GOOGLE" in (user.get("auth_providers") or [])):
            status = "VERIFIED"
        states[kind] = status
    return {"states": states,
            "verified": [k for k, v in states.items() if v == "VERIFIED"],
            "providers_enabled": bool(config.FEATURE_FLAGS.get("VERIFICATION_ENABLED"))}


async def public_verified(user_id: str) -> list[str]:
    """Only verified states are public — never the absence of a check."""
    return (await verification(user_id))["verified"]


# ---------------------------------------------------------------------------
# Owner read / update
# ---------------------------------------------------------------------------

def options() -> dict:
    return {
        "looking_for": [{"value": k, "label": v} for k, v in config.LOOKING_FOR_OPTIONS.items()],
        "interest_groups": [{"group": g, "items": items}
                            for g, items in config.INTEREST_CATALOG.items()],
        "lifestyle": config.LIFESTYLE_OPTIONS,
        "languages": config.LANGUAGE_OPTIONS,
        "dating_intents": [{"value": k, "label": v}
                           for k, v in config.DATING_INTENT_OPTIONS.items()],
        "dating_genders": config.DATING_GENDER_OPTIONS,
        "dating_interested_in": config.DATING_INTERESTED_IN_OPTIONS,
        "dating_visibility": config.DATING_VISIBILITY_OPTIONS,
        "relationship_preferences": config.RELATIONSHIP_PREFERENCE_OPTIONS,
        "experience_categories": [{"value": k, **v}
                                  for k, v in config.EXPERIENCE_CATEGORIES.items()],
        "quick_questions": [{"key": k, "question": q,
                             "choices": config.QUICK_QUESTION_CHOICES.get(k, [])}
                            for k, q in config.QUICK_QUESTIONS.items()],
        "prompts": [{"key": k, "prompt": v} for k, v in config.PROFILE_PROMPTS.items()],
        "location_directory": location_service.directory(),
        "distance_km_options": config.DISTANCE_KM_OPTIONS,
        "experience_groups": [{"value": k, "label": v["label"]}
                              for k, v in config.EXPERIENCE_DISCOVERY_GROUPS.items()],
        "minimum_age": config.MINIMUM_AGE,
        "limits": {"intro": config.PEOPLE_INTRO_MAX_LENGTH,
                   "text": config.PEOPLE_TEXT_MAX_LENGTH,
                   "headline": config.DIGITAL_TITLE_MAX_LENGTH,
                   "interests": config.PEOPLE_INTERESTS_MAX,
                   "quick_answers": config.QUICK_ANSWERS_MAX,
                   "quick_answer": config.QUICK_ANSWER_MAX_LENGTH,
                   "prompts_min": config.PROFILE_PROMPTS_MIN,
                   "prompts_max": config.PROFILE_PROMPTS_MAX,
                   "prompt": config.PROFILE_PROMPT_MAX_LENGTH},
    }


async def my_profile(user_id: str) -> dict:
    await citizen_service.ensure_profile(user_id)
    profile = await raw_profile(user_id)
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    avatar = await db.avatars.find_one({"user_id": user_id}, {"image_url": 1, "source": 1})
    settings = await citizen_service.read_settings(user_id)
    dating = await db.dating_profiles.find_one({"user_id": user_id}) or {}
    return {
        "alexander_id": (identity or {}).get("alexander_id"),
        "avatar_url": (avatar or {}).get("image_url"),
        "avatar_source": (avatar or {}).get("source"),
        "headline": profile.get("digital_title"),
        "intro": profile.get("bio"),
        "birth_date": profile.get("birth_date"),     # owner only
        "age": age_from(profile.get("birth_date")),
        "home_city": profile.get("home_city"),
        "home_country": profile.get("home_country"),
        "location": location_label(profile),
        "languages": profile.get("languages") or [],
        "interests": profile.get("interests") or [],
        "looking_for": profile.get("looking_for") or [],
        "personality": profile.get("personality"),
        "lifestyle_tags": profile.get("lifestyle_tags") or [],
        "occupation": profile.get("occupation"),
        "education": profile.get("education"),
        "travel_interests": profile.get("travel_interests") or [],
        "quick_answers": quick_answer_views(profile),
        "prompts": prompt_views(profile),
        "home_region": profile.get("home_region"),
        "nationality": profile.get("nationality"),
        "places_lived": profile.get("places_lived") or [],
        "places_visited": profile.get("places_visited") or [],
        "want_to_visit": profile.get("want_to_visit") or [],
        "dating_enabled": bool(dating.get("enabled")),
        "dating_intent": dating.get("intent"),
        "privacy": {
            "show_age": settings.show_age, "show_location": settings.show_location,
            "profile_visibility": citizen_service.effective_visibility(settings),
            "discoverable": settings.discoverable,
            "allow_messages_from": settings.allow_messages_from,
            "allow_connection_requests": settings.allow_connection_requests,
            "allow_experience_invites_from": settings.allow_experience_invites_from,
        },
        "completeness": await completeness(user_id),
        "verification": await verification(user_id),
        "counts": await social_service.counts(user_id),
    }


async def update_profile(user_id: str, payload, ip: str | None = None) -> dict:
    await citizen_service.ensure_profile(user_id)
    updates: dict = {}
    if payload.headline is not None:
        updates["digital_title"] = clean_text(payload.headline, config.DIGITAL_TITLE_MAX_LENGTH)
    if payload.intro is not None:
        updates["bio"] = clean_text(payload.intro, config.PEOPLE_INTRO_MAX_LENGTH)
    if payload.birth_date is not None:
        if payload.birth_date == "":
            raise invalid_request("Your date of birth is required on Alexanders.life.")
        born = parse_birth_date(payload.birth_date)
        age = age_from(born.isoformat())
        if age is None or age < config.MINIMUM_AGE:
            raise invalid_request(
                f"Alexanders.life is only for people aged {config.MINIMUM_AGE} and over.")
        if age > config.MAXIMUM_AGE:
            raise invalid_request("Enter a valid date of birth.")
        updates["birth_date"] = born.isoformat()
    for field in ("home_city", "home_country"):
        value = getattr(payload, field)
        if value is not None:
            updates[field] = clean_text(value, 60)
    for field in ("personality",):
        value = getattr(payload, field)
        if value is not None:
            updates[field] = clean_text(value, config.PEOPLE_TEXT_MAX_LENGTH)
    for field in ("occupation", "education"):
        value = getattr(payload, field)
        if value is not None:
            updates[field] = clean_text(value, config.PEOPLE_SHORT_TEXT_MAX_LENGTH)
    if payload.languages is not None:
        updates["languages"] = clean_list(payload.languages, None, 8, 30)
    if payload.interests is not None:
        updates["interests"] = clean_list(payload.interests, None, config.PEOPLE_INTERESTS_MAX, 30)
    if payload.looking_for is not None:
        updates["looking_for"] = clean_list(payload.looking_for, LIST_FIELDS["looking_for"], 8)
    if payload.lifestyle_tags is not None:
        updates["lifestyle_tags"] = clean_list(payload.lifestyle_tags, config.LIFESTYLE_OPTIONS, 8)
    if payload.travel_interests is not None:
        updates["travel_interests"] = clean_list(payload.travel_interests, None, 10, 40)
    for field in ("home_region", "nationality"):
        value = getattr(payload, field)
        if value is not None:
            updates[field] = clean_text(value, 60)
    for field in ("places_lived", "places_visited", "want_to_visit"):
        value = getattr(payload, field)
        if value is not None:
            updates[field] = clean_list(value, None, 10, 40)
    if payload.quick_answers is not None:
        updates["quick_answers"] = _clean_answers(
            payload.quick_answers, config.QUICK_QUESTIONS, config.QUICK_ANSWERS_MAX,
            config.QUICK_ANSWER_MAX_LENGTH)
    if payload.prompts is not None:
        updates["prompts"] = _clean_answers(
            payload.prompts, config.PROFILE_PROMPTS, config.PROFILE_PROMPTS_MAX,
            config.PROFILE_PROMPT_MAX_LENGTH)

    if updates:
        updates["updated_at"] = utcnow_iso()
        await db.citizen_profiles.update_one({"user_id": user_id}, {"$set": updates})
        await audit_service.record(
            audit_service.SOCIAL_PROFILE_UPDATED, actor_user_id=user_id,
            metadata={"fields": [k for k in updates if k not in ("updated_at", "birth_date")],
                      "people_profile": True}, ip=ip,
        )
    return await my_profile(user_id)


# ---------------------------------------------------------------------------
# Public (privacy-checked) people view
# ---------------------------------------------------------------------------

async def visible_people_fields(target_user_id: str, viewer_user_id: str | None,
                                settings=None, profile: dict | None = None) -> dict:
    """The social-identity fields a given viewer may see. Server-side privacy only."""
    settings = settings or await citizen_service.read_settings(target_user_id)
    profile = profile or await raw_profile(target_user_id)
    is_self = bool(viewer_user_id) and viewer_user_id == target_user_id
    visibility = await citizen_service.viewer_visibility(target_user_id, viewer_user_id, settings)
    if visibility != ProfileVisibility.PUBLIC.value and not is_self:
        return {"headline": profile.get("digital_title") if visibility != "PRIVATE" else None}
    return {
        "headline": profile.get("digital_title"),
        "intro": profile.get("bio"),
        "age": age_from(profile.get("birth_date")) if (settings.show_age or is_self) else None,
        "location": location_label(profile) if (settings.show_location or is_self) else None,
        "languages": profile.get("languages") or [],
        "interests": profile.get("interests") or [],
        "looking_for": profile.get("looking_for") or [],
        "looking_for_labels": [config.LOOKING_FOR_OPTIONS.get(x, x)
                               for x in profile.get("looking_for") or []],
        "personality": profile.get("personality"),
        "lifestyle_tags": profile.get("lifestyle_tags") or [],
        "occupation": profile.get("occupation"),
        "education": profile.get("education"),
        "travel_interests": profile.get("travel_interests") or [],
        "quick_answers": quick_answer_views(profile),
        "prompts": prompt_views(profile),
        # General geography only (region/city names) — never coordinates.
        "region": profile.get("home_region") if (settings.show_location or is_self) else None,
        "nationality": profile.get("nationality"),
        "places_lived": profile.get("places_lived") or [],
        "places_visited": profile.get("places_visited") or [],
        "want_to_visit": profile.get("want_to_visit") or [],
    }


def _clean_answers(items, catalog: dict, maximum: int, text_max: int) -> list[dict]:
    """[{key, answer}] restricted to known keys, one answer per key, bounded."""
    out, seen = [], set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key") or "").upper()
        answer = clean_text(item.get("answer") if isinstance(item.get("answer"), str) else None,
                            text_max)
        if key not in catalog or key in seen or not answer:
            continue
        seen.add(key)
        out.append({"key": key, "answer": answer})
        if len(out) >= maximum:
            break
    return out


def quick_answer_views(profile: dict) -> list[dict]:
    return [{"key": a["key"], "question": config.QUICK_QUESTIONS.get(a["key"]),
             "answer": a.get("answer")}
            for a in profile.get("quick_answers") or [] if a.get("key") in config.QUICK_QUESTIONS]


def prompt_views(profile: dict) -> list[dict]:
    return [{"key": a["key"], "prompt": config.PROFILE_PROMPTS.get(a["key"]),
             "answer": a.get("answer")}
            for a in profile.get("prompts") or [] if a.get("key") in config.PROFILE_PROMPTS]


async def record_view(viewer_user_id: str, target_user_id: str):
    """Anonymous 'someone viewed your profile' — at most one per viewer/target/day."""
    if viewer_user_id == target_user_id or not config.FEATURE_FLAGS.get("PROFILE_VIEWS_ENABLED"):
        return
    try:
        viewer_settings = await citizen_service.read_settings(viewer_user_id)
        if not viewer_settings.record_profile_views:
            return
        day = datetime.now(timezone.utc).date().isoformat()
        result = await db.profile_interactions.update_one(
            {"kind": "VIEW", "actor_user_id": viewer_user_id,
             "target_user_id": target_user_id, "day": day},
            {"$setOnInsert": {"_id": f"VIEW:{viewer_user_id}:{target_user_id}:{day}",
                              "created_at": utcnow_iso(), "updated_at": utcnow_iso()}},
            upsert=True,
        )
        if result.upserted_id is not None:
            await notification_service.create(
                recipient_user_id=target_user_id,
                notification_type=NotificationType.PROFILE_VIEWED.value,
                actor_user_id=None, target_type="PROFILE", target_id=None,
                message="Someone viewed your profile today.",
                event_key=f"PROFILE_VIEWED:{target_user_id}:{day}", refresh=True,
            )
    except Exception:  # pragma: no cover - never block a profile read
        logger.exception("profile view record failed")


async def views_this_week(user_id: str) -> int:
    from datetime import timedelta
    since = (datetime.now(timezone.utc).date() - timedelta(days=7)).isoformat()
    return await db.profile_interactions.count_documents(
        {"kind": "VIEW", "target_user_id": user_id, "day": {"$gte": since}})


# ---------------------------------------------------------------------------
# Profile photo gallery
#
# Reuses the existing media pipeline (`/api/avatar/upload` -> `db.media`) and
# the existing avatar as the PRIMARY photo, so every avatar URL keeps working.
# Storage itself sits behind `storage_service`; when it is not configured the
# gallery still reads/reorders/removes, and uploads report STORAGE_UNAVAILABLE.
# ---------------------------------------------------------------------------

def _photo_url(media_path: str) -> str:
    return f"/api/media/{media_path}"


_MEDIA_PREFIX = "/api/media/"


async def _avatar_media_path(user_id: str) -> str | None:
    """Storage path of the uploaded avatar (= primary photo).

    avatar_service.set_avatar stores `image_url` (/api/media/<storage_path>), not a
    `media_path` field — derive the storage path from it so the comparison with
    photos[].media_path works (fixes is_primary always false and new photos
    silently replacing the primary).
    """
    avatar = await db.avatars.find_one({"user_id": user_id},
                                       {"media_path": 1, "source": 1, "image_url": 1})
    if not avatar or avatar.get("source") != "UPLOAD":
        return None
    if avatar.get("media_path"):
        return avatar["media_path"].lstrip("/")
    url = avatar.get("image_url") or ""
    return url[len(_MEDIA_PREFIX):] if url.startswith(_MEDIA_PREFIX) else None


def _photo_views(photos: list[dict], primary_path: str | None) -> list[dict]:
    return [{"photo_id": p["photo_id"], "url": _photo_url(p["media_path"]),
             "is_primary": p["media_path"] == primary_path, "created_at": p.get("created_at")}
            for p in photos]


async def gallery(user_id: str) -> dict:
    from . import storage_service
    profile = await raw_profile(user_id)
    photos = profile.get("photos") or []
    primary = await _avatar_media_path(user_id)
    avatar = await db.avatars.find_one({"user_id": user_id}, {"image_url": 1})
    return {"photos": _photo_views(photos, primary),
            "primary_url": (avatar or {}).get("image_url"),
            "max_photos": config.PROFILE_PHOTOS_MAX,
            "storage_available": storage_service.is_configured()}


async def add_photo(user_id: str, media_path: str) -> dict:
    from ..models import new_id
    owned = await db.media.find_one({"storage_path": media_path, "user_id": user_id,
                                     "is_deleted": {"$ne": True}})
    if not owned:
        raise invalid_request("Unknown photo. Upload it first.")
    await citizen_service.ensure_profile(user_id)
    profile = await raw_profile(user_id)
    photos = profile.get("photos") or []
    if any(p["media_path"] == media_path for p in photos):
        return await gallery(user_id)
    if len(photos) >= config.PROFILE_PHOTOS_MAX:
        raise invalid_request(f"You can add up to {config.PROFILE_PHOTOS_MAX} photos.")
    photos.append({"photo_id": new_id(), "media_path": media_path, "created_at": utcnow_iso()})
    await db.citizen_profiles.update_one({"user_id": user_id},
                                         {"$set": {"photos": photos, "updated_at": utcnow_iso()}})
    # The first photo becomes the primary photo when the person has no uploaded avatar.
    if not await _avatar_media_path(user_id):
        from . import avatar_service
        await avatar_service.set_avatar(user_id, preset_id=None, media_path=media_path)
    return await gallery(user_id)


async def remove_photo(user_id: str, photo_id: str) -> dict:
    profile = await raw_profile(user_id)
    photos = profile.get("photos") or []
    target = next((p for p in photos if p["photo_id"] == photo_id), None)
    if not target:
        raise invalid_request("That photo is not in your gallery.")
    remaining = [p for p in photos if p["photo_id"] != photo_id]
    await db.citizen_profiles.update_one({"user_id": user_id},
                                         {"$set": {"photos": remaining, "updated_at": utcnow_iso()}})
    if await _avatar_media_path(user_id) == target["media_path"] and remaining:
        from . import avatar_service
        await avatar_service.set_avatar(user_id, preset_id=None,
                                        media_path=remaining[0]["media_path"])
    return await gallery(user_id)


async def reorder_photos(user_id: str, photo_ids: list[str]) -> dict:
    profile = await raw_profile(user_id)
    photos = profile.get("photos") or []
    by_id = {p["photo_id"]: p for p in photos}
    ordered = [by_id[i] for i in photo_ids if i in by_id]
    ordered += [p for p in photos if p["photo_id"] not in photo_ids]
    await db.citizen_profiles.update_one({"user_id": user_id},
                                         {"$set": {"photos": ordered, "updated_at": utcnow_iso()}})
    return await gallery(user_id)


async def set_primary_photo(user_id: str, photo_id: str, ip: str | None = None) -> dict:
    from . import avatar_service
    profile = await raw_profile(user_id)
    target = next((p for p in profile.get("photos") or [] if p["photo_id"] == photo_id), None)
    if not target:
        raise invalid_request("That photo is not in your gallery.")
    await avatar_service.set_avatar(user_id, preset_id=None, media_path=target["media_path"], ip=ip)
    return await gallery(user_id)


async def visible_photos(target_user_id: str, viewer_user_id: str | None) -> list[str]:
    """Gallery URLs for viewers who may see the full profile (PUBLIC visibility)."""
    settings = await citizen_service.read_settings(target_user_id)
    visibility = await citizen_service.viewer_visibility(target_user_id, viewer_user_id, settings)
    if visibility != "PUBLIC" and viewer_user_id != target_user_id:
        return []
    profile = await raw_profile(target_user_id)
    return [_photo_url(p["media_path"]) for p in profile.get("photos") or []]
