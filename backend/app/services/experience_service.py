"""Experiences — "Don't just match people. Give them something to do together."

Experiences happen inside the Alexander world and only reference existing
geography (cities / places). Uses its own dedicated SOCIAL_EXPERIENCES_ENABLED
flag — the reserved EVENTS flag stays off. Blocks, profile visibility and
invitation permissions are enforced on every read and write. No ALEX moves.
"""
from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import ApiError, interaction_not_allowed, invalid_request, self_interaction
from ..models import (
    Experience, ExperienceInvitation, ExperienceParticipant, ExperienceStatus,
    NotificationType, utcnow_iso,
)
from ..security import rate_limit
from . import audit_service, citizen_service, dating_service, notification_service, \
    profile_service, social_service

LIVE = [ExperienceStatus.OPEN.value, ExperienceStatus.FULL.value]


def experience_not_found():
    return ApiError(404, "EXPERIENCE_NOT_FOUND", "This experience is not available.")


def _limit(action: str, user_id: str):
    rule = config.SOCIAL_SAFETY_RATE_LIMITS.get(action)
    if rule:
        rate_limit(f"experience:{action}:{user_id}", limit=rule[0], window_seconds=rule[1])


def _parse_start(value: str | None) -> str | None:
    if not value:
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise invalid_request("Choose a valid date and time.")
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    if stamp < datetime.now(timezone.utc):
        raise invalid_request("Choose a time in the future.")
    return stamp.astimezone(timezone.utc).isoformat()


async def _participant_ids(experience_id: str) -> list[str]:
    docs = await db.experience_participants.find(
        {"experience_id": experience_id, "status": "JOINED"}, {"user_id": 1}).to_list(100)
    return [d["user_id"] for d in docs]


async def _can_see(doc: dict, viewer_user_id: str) -> bool:
    if doc.get("status") == ExperienceStatus.REMOVED.value:
        return False
    host = doc["host_user_id"]
    if viewer_user_id == host:
        return True
    if await social_service.is_blocked(viewer_user_id, host):
        return False
    participants = await _participant_ids(doc["_id"])
    if viewer_user_id in participants:
        return True
    invited = await db.experience_invitations.find_one(
        {"experience_id": doc["_id"], "invitee_user_id": viewer_user_id,
         "status": {"$in": ["PENDING", "ACCEPTED"]}}, {"_id": 1})
    if invited:
        return True
    visibility = doc.get("visibility", "PUBLIC")
    if visibility == "INVITE_ONLY":
        return False
    if visibility == "CONNECTIONS":
        return await social_service.are_connected(viewer_user_id, host)
    settings = await citizen_service.read_settings(host)
    return settings.show_experiences and \
        await citizen_service.is_discoverable(host, viewer_user_id, settings)


async def _person_mini(user_id: str, viewer_user_id: str) -> dict | None:
    settings = await citizen_service.read_settings(user_id)
    if user_id != viewer_user_id and not await citizen_service.is_discoverable(
            user_id, viewer_user_id, settings) and \
            not await social_service.are_connected(user_id, viewer_user_id):
        return None
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    avatar = await db.avatars.find_one({"user_id": user_id}, {"image_url": 1})
    profile = await profile_service.raw_profile(user_id)
    return {"alexander_id": (identity or {}).get("alexander_id"),
            "avatar_url": (avatar or {}).get("image_url"),
            "headline": profile.get("digital_title"),
            "is_self": user_id == viewer_user_id}


async def view(doc: dict, viewer_user_id: str, *, detail: bool = False) -> dict:
    category = config.EXPERIENCE_CATEGORIES.get(doc.get("category"), {})
    participants = await _participant_ids(doc["_id"])
    blocked = await social_service.blocked_user_ids(viewer_user_id)
    out = {
        "experience_id": doc["_id"],
        "title": doc.get("title"),
        "category": doc.get("category"),
        "category_label": category.get("label"),
        "category_icon": category.get("icon"),
        "category_group": category.get("group"),
        "description": doc.get("description"),
        "visibility": doc.get("visibility"),
        "looking_for_company": doc.get("looking_for_company"),
        "city_id": doc.get("city_id"), "city_name": doc.get("city_name"),
        "country_name": doc.get("country_name"),
        "place_id": doc.get("place_id"), "place_name": doc.get("place_name"),
        "starts_at": doc.get("starts_at"),
        "duration_minutes": doc.get("duration_minutes"),
        "capacity": doc.get("capacity"),
        "participant_count": len(participants),
        "spots_left": max(0, (doc.get("capacity") or 2) - len(participants)),
        "status": doc.get("status"),
        "interests": doc.get("interests") or [],
        "host": await _person_mini(doc["host_user_id"], viewer_user_id),
        "is_host": doc["host_user_id"] == viewer_user_id,
        "joined": viewer_user_id in participants,
        "created_at": doc.get("created_at"),
    }
    invitation = await db.experience_invitations.find_one(
        {"experience_id": doc["_id"], "invitee_user_id": viewer_user_id, "status": "PENDING"})
    out["invitation_id"] = (invitation or {}).get("_id")
    if detail:
        people = []
        for uid in participants:
            if uid in blocked:
                continue
            mini = await _person_mini(uid, viewer_user_id)
            if mini:
                people.append(mini)
        out["participants"] = people
        out["hidden_participants"] = len(participants) - len(people)
    return out


async def _resolve_place(city_id: str | None, place_id: str | None) -> dict:
    out: dict = {}
    if place_id:
        place = await db.places.find_one({"$or": [{"_id": place_id}, {"code": place_id}]})
        if not place:
            raise invalid_request("That place does not exist in Alexander.")
        out.update({"place_id": place["_id"], "place_name": place.get("name")})
        city_id = city_id or place.get("city_id")
    if city_id:
        city = await db.cities.find_one({"$or": [{"_id": city_id}, {"code": city_id},
                                                 {"city_code": city_id.upper()}]})
        if not city:
            raise invalid_request("That city does not exist in Alexander.")
        country = await db.countries.find_one({"_id": city.get("country_id")}, {"name": 1})
        out.update({"city_id": city["_id"], "city_name": city.get("name"),
                    "country_name": (country or {}).get("name")})
    return out


async def can_invite(inviter_user_id: str, invitee_user_id: str) -> bool:
    if inviter_user_id == invitee_user_id:
        return False
    if await social_service.is_blocked(inviter_user_id, invitee_user_id):
        return False
    settings = await citizen_service.read_settings(invitee_user_id)
    permission = settings.allow_experience_invites_from or \
        config.DEFAULT_EXPERIENCE_INVITE_PERMISSION
    if permission == "NOBODY":
        return False
    if permission == "CONNECTIONS_ONLY":
        return await social_service.are_connected(inviter_user_id, invitee_user_id) or \
            await dating_service.is_matched(inviter_user_id, invitee_user_id)
    return True


# ---------------------------------------------------------------------------
# Writes
# ---------------------------------------------------------------------------

async def create(host_user_id: str, payload, ip: str | None = None) -> dict:
    _limit("experience_create", host_user_id)
    if payload.category not in config.EXPERIENCE_CATEGORIES:
        raise invalid_request("Choose an experience type.")
    if payload.visibility not in config.EXPERIENCE_VISIBILITY_OPTIONS:
        raise invalid_request("Choose who can see this experience.")
    active = await db.experiences.count_documents({"host_user_id": host_user_id,
                                                   "status": {"$in": LIVE}})
    if active >= config.EXPERIENCE_ACTIVE_LIMIT_PER_HOST:
        raise invalid_request("You already have many open experiences. Close one first.")
    title = profile_service.clean_text(payload.title, config.EXPERIENCE_TITLE_MAX_LENGTH)
    if not title or len(title) < 3:
        raise invalid_request("Give your experience a title.")
    location = await _resolve_place(payload.city_id, payload.place_id)
    experience = Experience(
        host_user_id=host_user_id, title=title, category=payload.category,
        description=profile_service.clean_text(payload.description,
                                               config.EXPERIENCE_DESCRIPTION_MAX_LENGTH),
        visibility=payload.visibility, looking_for_company=payload.looking_for_company,
        starts_at=_parse_start(payload.starts_at),
        duration_minutes=payload.duration_minutes,
        capacity=max(config.EXPERIENCE_CAPACITY_MIN,
                     min(payload.capacity, config.EXPERIENCE_CAPACITY_MAX)),
        interests=profile_service.clean_list(payload.interests, None, 6, 30),
        **location,
    )
    await db.experiences.insert_one(experience.to_mongo())
    await db.experience_participants.insert_one(ExperienceParticipant(
        experience_id=experience.id, user_id=host_user_id, role="HOST").to_mongo())
    await audit_service.record("EXPERIENCE_CREATED", actor_user_id=host_user_id,
                               metadata={"experience_id": experience.id,
                                         "category": experience.category}, ip=ip)
    invite_error = None
    if payload.invite_alexander_id:
        try:
            await invite(host_user_id, experience.id, payload.invite_alexander_id,
                         payload.invite_message, ip=ip)
        except ApiError as exc:  # the experience still exists; tell the host why
            invite_error = (exc.detail or {}).get("message") if isinstance(exc.detail, dict) \
                else str(exc.detail)
    result = await detail(host_user_id, experience.id)
    result["invite_error"] = invite_error
    return result


async def _load(experience_id: str) -> dict:
    doc = await db.experiences.find_one({"_id": experience_id})
    if not doc:
        raise experience_not_found()
    return doc


async def _refresh_status(experience_id: str):
    doc = await _load(experience_id)
    if doc["status"] not in LIVE:
        return
    count = len(await _participant_ids(experience_id))
    status = ExperienceStatus.FULL.value if count >= doc.get("capacity", 2) \
        else ExperienceStatus.OPEN.value
    await db.experiences.update_one({"_id": experience_id},
                                    {"$set": {"participant_count": count, "status": status,
                                              "updated_at": utcnow_iso()}})


async def join(user_id: str, experience_id: str, ip: str | None = None,
               via_invitation: bool = False) -> dict:
    doc = await _load(experience_id)
    if not await _can_see(doc, user_id):
        raise experience_not_found()
    if doc["host_user_id"] == user_id:
        return await detail(user_id, experience_id)
    if doc["status"] != ExperienceStatus.OPEN.value:
        raise invalid_request("This experience is not open to join right now.")
    if doc.get("visibility") == "INVITE_ONLY" and not via_invitation:
        invited = await db.experience_invitations.find_one(
            {"experience_id": experience_id, "invitee_user_id": user_id,
             "status": {"$in": ["PENDING", "ACCEPTED"]}})
        if not invited:
            raise interaction_not_allowed()
    participants = await _participant_ids(experience_id)
    if user_id in participants:
        return await detail(user_id, experience_id)
    if len(participants) >= doc.get("capacity", 2):
        raise invalid_request("This experience is full.")
    now = utcnow_iso()
    try:
        await db.experience_participants.update_one(
            {"experience_id": experience_id, "user_id": user_id},
            {"$set": {"status": "JOINED", "role": "GUEST", "updated_at": now},
             "$setOnInsert": {"_id": ExperienceParticipant(experience_id=experience_id,
                                                           user_id=user_id).id,
                              "created_at": now}},
            upsert=True)
    except DuplicateKeyError:
        pass
    await _refresh_status(experience_id)
    me = await social_service.alexander_id_of(user_id)
    await notification_service.create(
        recipient_user_id=doc["host_user_id"],
        notification_type=NotificationType.EXPERIENCE_JOINED.value,
        actor_user_id=user_id, target_type="EXPERIENCE", target_id=experience_id,
        message=f"{me} joined your experience “{doc.get('title')}”.",
        event_key=f"EXPERIENCE_JOINED:{experience_id}:{user_id}",
        metadata={"alexander_id": me, "experience_id": experience_id},
    )
    await audit_service.record("EXPERIENCE_JOINED", actor_user_id=user_id,
                               metadata={"experience_id": experience_id}, ip=ip)
    return await detail(user_id, experience_id)


async def leave(user_id: str, experience_id: str) -> dict:
    doc = await _load(experience_id)
    if doc["host_user_id"] == user_id:
        raise invalid_request("Hosts can cancel the experience instead.")
    await db.experience_participants.update_one(
        {"experience_id": experience_id, "user_id": user_id},
        {"$set": {"status": "LEFT", "updated_at": utcnow_iso()}})
    await _refresh_status(experience_id)
    return {"experience_id": experience_id, "joined": False}


async def cancel(user_id: str, experience_id: str, ip: str | None = None) -> dict:
    doc = await _load(experience_id)
    if doc["host_user_id"] != user_id:
        raise interaction_not_allowed()
    await db.experiences.update_one({"_id": experience_id}, {"$set": {
        "status": ExperienceStatus.CANCELLED.value, "updated_at": utcnow_iso()}})
    await db.experience_invitations.update_many(
        {"experience_id": experience_id, "status": "PENDING"},
        {"$set": {"status": "CANCELLED", "updated_at": utcnow_iso()}})
    await audit_service.record("EXPERIENCE_CANCELLED", actor_user_id=user_id,
                               metadata={"experience_id": experience_id}, ip=ip)
    return await detail(user_id, experience_id)


async def invite(inviter_user_id: str, experience_id: str, alexander_id: str,
                 message: str | None = None, ip: str | None = None) -> dict:
    _limit("experience_invite", inviter_user_id)
    doc = await _load(experience_id)
    participants = await _participant_ids(experience_id)
    if inviter_user_id not in participants:
        raise interaction_not_allowed()
    if doc["status"] not in LIVE:
        raise invalid_request("This experience is no longer open.")
    identity = await social_service.resolve_citizen(alexander_id)
    invitee = identity["user_id"]
    if invitee == inviter_user_id:
        raise self_interaction()
    if invitee in participants:
        raise invalid_request("They have already joined.")
    if not await can_invite(inviter_user_id, invitee):
        raise ApiError(403, "INVITES_NOT_ACCEPTED",
                       "This person isn't accepting experience invitations from you yet.")
    now = utcnow_iso()
    invitation = ExperienceInvitation(
        experience_id=experience_id, inviter_user_id=inviter_user_id, invitee_user_id=invitee,
        message=profile_service.clean_text(message, config.PEOPLE_TEXT_MAX_LENGTH))
    await db.experience_invitations.update_one(
        {"experience_id": experience_id, "invitee_user_id": invitee},
        {"$set": {"inviter_user_id": inviter_user_id, "message": invitation.message,
                  "status": "PENDING", "responded_at": None, "updated_at": now},
         "$setOnInsert": {"_id": invitation.id, "created_at": now}},
        upsert=True)
    stored = await db.experience_invitations.find_one(
        {"experience_id": experience_id, "invitee_user_id": invitee})
    me = await social_service.alexander_id_of(inviter_user_id)
    await notification_service.create(
        recipient_user_id=invitee,
        notification_type=NotificationType.EXPERIENCE_INVITE.value,
        actor_user_id=inviter_user_id, target_type="EXPERIENCE", target_id=experience_id,
        message=f"{me} invited you to “{doc.get('title')}”.",
        event_key=f"EXPERIENCE_INVITE:{experience_id}:{invitee}", refresh=True,
        metadata={"alexander_id": me, "experience_id": experience_id,
                  "invitation_id": stored["_id"]},
    )
    await audit_service.record("EXPERIENCE_INVITED", actor_user_id=inviter_user_id,
                               target_user_id=invitee,
                               metadata={"experience_id": experience_id}, ip=ip)
    return {"invitation_id": stored["_id"], "status": "PENDING", "alexander_id": alexander_id}


async def respond(user_id: str, invitation_id: str, action: str, ip: str | None = None) -> dict:
    invitation = await db.experience_invitations.find_one(
        {"_id": invitation_id, "invitee_user_id": user_id})
    if not invitation:
        raise experience_not_found()
    if invitation["status"] != "PENDING":
        raise invalid_request("This invitation has already been answered.")
    status = "ACCEPTED" if action == "ACCEPT" else "DECLINED"
    await db.experience_invitations.update_one({"_id": invitation_id}, {"$set": {
        "status": status, "responded_at": utcnow_iso(), "updated_at": utcnow_iso()}})
    if status == "DECLINED":
        return {"invitation_id": invitation_id, "status": status}
    result = await join(user_id, invitation["experience_id"], ip=ip, via_invitation=True)
    me = await social_service.alexander_id_of(user_id)
    await notification_service.create(
        recipient_user_id=invitation["inviter_user_id"],
        notification_type=NotificationType.EXPERIENCE_ACCEPTED.value,
        actor_user_id=user_id, target_type="EXPERIENCE", target_id=invitation["experience_id"],
        message=f"{me} accepted your invitation.",
        event_key=f"EXPERIENCE_ACCEPTED:{invitation_id}",
        metadata={"alexander_id": me, "experience_id": invitation["experience_id"]},
    )
    return {"invitation_id": invitation_id, "status": status, "experience": result}


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------

async def detail(viewer_user_id: str, experience_id: str) -> dict:
    doc = await _load(experience_id)
    if not await _can_see(doc, viewer_user_id):
        raise experience_not_found()
    return await view(doc, viewer_user_id, detail=True)


async def _visible(query: dict, viewer_user_id: str, *, sort=("starts_at", 1),
                   limit: int = config.EXPERIENCE_PAGE_SIZE) -> list[dict]:
    docs = await db.experiences.find(query).sort(*sort).to_list(200)
    out = []
    for doc in docs:
        if await _can_see(doc, viewer_user_id):
            out.append(await view(doc, viewer_user_id))
        if len(out) >= limit:
            break
    return out


async def browse(viewer_user_id: str, *, category: str | None = None,
                 city: str | None = None) -> dict:
    now = utcnow_iso()
    base: dict = {"status": {"$in": LIVE}, "$or": [{"starts_at": None},
                                                   {"starts_at": {"$gte": now}}]}
    if category and category in config.EXPERIENCE_CATEGORIES:
        base["category"] = category
    if city:
        resolved = await _resolve_place(city, None)
        base["city_id"] = resolved.get("city_id")
    world = await db.citizen_world.find_one({"user_id": viewer_user_id}, {"current_city_id": 1})
    my_city = (world or {}).get("current_city_id")
    digital = [k for k, v in config.EXPERIENCE_CATEGORIES.items() if v["group"] == "DIGITAL"]
    travel = [k for k, v in config.EXPERIENCE_CATEGORIES.items() if v["group"] == "TRAVEL"]
    sections = {
        "popular": await _visible(base, viewer_user_id, sort=("participant_count", -1), limit=8),
        "happening_soon": await _visible({**base, "starts_at": {"$gte": now}}, viewer_user_id,
                                         limit=8),
        "looking_for_company": await _visible({**base, "looking_for_company": True,
                                               "status": ExperienceStatus.OPEN.value},
                                              viewer_user_id, sort=("created_at", -1), limit=8),
        "near_you": await _visible({**base, "city_id": my_city}, viewer_user_id, limit=8)
        if my_city and not city else [],
        "digital": await _visible({**base, "category": {"$in": digital}}, viewer_user_id,
                                  limit=8) if not category else [],
        "travel": await _visible({**base, "category": {"$in": travel}}, viewer_user_id,
                                 limit=8) if not category else [],
    }
    return {"sections": sections,
            "categories": [{"value": k, **v} for k, v in config.EXPERIENCE_CATEGORIES.items()],
            "current_city_id": my_city}


async def mine(user_id: str) -> dict:
    joined = await db.experience_participants.find(
        {"user_id": user_id, "status": "JOINED"}, {"experience_id": 1}).to_list(200)
    ids = [d["experience_id"] for d in joined]
    docs = await db.experiences.find({"_id": {"$in": ids}}).sort("starts_at", 1).to_list(200)
    upcoming, past = [], []
    now = utcnow_iso()
    for doc in docs:
        item = await view(doc, user_id)
        if doc["status"] in LIVE and (not doc.get("starts_at") or doc["starts_at"] >= now):
            upcoming.append(item)
        else:
            past.append(item)
    return {"upcoming": upcoming, "past": past[:20]}


async def invitations(user_id: str) -> dict:
    docs = await db.experience_invitations.find(
        {"invitee_user_id": user_id, "status": "PENDING"}).sort("updated_at", -1).to_list(50)
    blocked = await social_service.blocked_user_ids(user_id)
    items = []
    for inv in docs:
        if inv["inviter_user_id"] in blocked:
            continue
        exp = await db.experiences.find_one({"_id": inv["experience_id"]})
        if not exp or exp["status"] not in LIVE:
            continue
        items.append({"invitation_id": inv["_id"], "message": inv.get("message"),
                      "created_at": inv.get("updated_at"),
                      "inviter": await _person_mini(inv["inviter_user_id"], user_id),
                      "experience": await view(exp, user_id)})
    return {"items": items, "total": len(items)}


async def hosted_by(target_user_id: str, viewer_user_id: str, limit: int = 4) -> list[dict]:
    now = utcnow_iso()
    return await _visible({"host_user_id": target_user_id, "status": {"$in": LIVE},
                           "$or": [{"starts_at": None}, {"starts_at": {"$gte": now}}]},
                          viewer_user_id, limit=limit)


# ---------------------------------------------------------------------------
# Moderation (admin) — content & status only; never private messages
# ---------------------------------------------------------------------------

async def admin_list(status: str | None = None, limit: int = 100) -> dict:
    query = {"status": status} if status else {}
    docs = await db.experiences.find(query).sort("created_at", -1).to_list(limit)
    items = []
    for d in docs:
        host = await social_service.alexander_id_of(d["host_user_id"])
        reports = await db.reports.count_documents({"target_type": "EXPERIENCE",
                                                    "target_id": d["_id"]})
        items.append({"experience_id": d["_id"], "title": d.get("title"),
                      "category": d.get("category"), "status": d.get("status"),
                      "visibility": d.get("visibility"), "host": host,
                      "city_name": d.get("city_name"),
                      "participant_count": d.get("participant_count"),
                      "reports": reports, "created_at": d.get("created_at")})
    return {"items": items, "total": len(items)}


async def admin_moderate(experience_id: str, action: str, note: str | None,
                         admin_user_id: str, ip: str | None = None) -> dict:
    doc = await _load(experience_id)
    status = ExperienceStatus.REMOVED.value if action == "REMOVE" else ExperienceStatus.OPEN.value
    await db.experiences.update_one({"_id": experience_id}, {"$set": {
        "status": status, "moderation_note": (note or "")[:300] or None,
        "updated_at": utcnow_iso()}})
    if action == "RESTORE":
        await _refresh_status(experience_id)
    await audit_service.record("EXPERIENCE_MODERATED", actor_user_id=admin_user_id,
                               target_user_id=doc["host_user_id"],
                               metadata={"experience_id": experience_id, "action": action}, ip=ip)
    return {"experience_id": experience_id, "status": status}
