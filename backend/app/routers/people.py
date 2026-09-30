"""Social discovery API — Meet. Connect. Date. Live.

Every endpoint derives the acting person from the authenticated session and
respects Phase 5 privacy + block rules through the reused services.
"""
from fastapi import APIRouter, Depends, Query, Request

from .. import config
from ..db import db
from ..deps import client_ip, get_active_user, get_admin_user, get_onboarded_user
from ..errors import citizen_not_found, feature_disabled
from ..models import (
    ConversationMuteRequest, CreateExperienceRequest, DailyAnswerRequest, DatingProfileUpdateRequest,
    ExperienceInviteRequest, ExperienceModerationRequest, GroupMessageRequest, InterestRequest,
    MessageReactionRequest, ModerationActionRequest, PeopleProfileUpdateRequest, PhotoAddRequest,
    PhotoOrderRequest, ReportNoteRequest, ReportStatusUpdateRequest, User, pair_key,
)
from ..services import (
    citizen_service, daily_service, dating_service, discovery_service, experience_service,
    location_service, matching_service, messaging_service, profile_service, safety_service,
    social_service,
)

people_router = APIRouter(prefix="/people", tags=["people"])
discover_router = APIRouter(prefix="/discover", tags=["discover"])
dating_router = APIRouter(prefix="/dating", tags=["dating"])
matches_router = APIRouter(prefix="/matches", tags=["dating"])
experiences_router = APIRouter(prefix="/experiences", tags=["experiences"])
chat_router = APIRouter(tags=["messaging"])
safety_admin_router = APIRouter(prefix="/admin/safety", tags=["admin"])


def require_flag(flag: str):
    if not config.FEATURE_FLAGS.get(flag):
        raise feature_disabled()


async def people_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("PEOPLE_PROFILES_ENABLED")
    return user


async def discovery_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("DISCOVERY_ENABLED")
    return user


async def dating_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("DATING_ENABLED")
    return user


async def experience_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("SOCIAL_EXPERIENCES_ENABLED")
    return user


# ---------------------------------------------------------------------------
# People profiles
# ---------------------------------------------------------------------------

@people_router.get("/options")
async def people_options(_: User = Depends(get_active_user)):
    return profile_service.options()


@people_router.get("/me")
async def my_people_profile(user: User = Depends(get_active_user)):
    return await profile_service.my_profile(user.id)


@people_router.patch("/me")
async def update_my_people_profile(payload: PeopleProfileUpdateRequest, request: Request,
                                   user: User = Depends(people_user)):
    return await profile_service.update_profile(user.id, payload, ip=client_ip(request))


@people_router.get("/me/completeness")
async def my_completeness(user: User = Depends(get_active_user)):
    return await profile_service.completeness(user.id)


@people_router.get("/me/verification")
async def my_verification(user: User = Depends(people_user)):
    return await profile_service.verification(user.id)


@people_router.get("/me/photos")
async def my_photos(user: User = Depends(get_active_user)):
    return await profile_service.gallery(user.id)


@people_router.post("/me/photos")
async def add_my_photo(payload: PhotoAddRequest, user: User = Depends(get_active_user)):
    require_flag("PROFILE_GALLERY_ENABLED")
    return await profile_service.add_photo(user.id, payload.media_path)


@people_router.put("/me/photos/order")
async def reorder_my_photos(payload: PhotoOrderRequest, user: User = Depends(get_active_user)):
    return await profile_service.reorder_photos(user.id, payload.photo_ids)


@people_router.post("/me/photos/{photo_id}/primary")
async def primary_photo(photo_id: str, request: Request, user: User = Depends(get_active_user)):
    return await profile_service.set_primary_photo(user.id, photo_id, ip=client_ip(request))


@people_router.delete("/me/photos/{photo_id}")
async def delete_my_photo(photo_id: str, user: User = Depends(get_active_user)):
    return await profile_service.remove_photo(user.id, photo_id)


@people_router.get("/{alexander_id}/date-ideas")
async def first_date_ideas(alexander_id: str, user: User = Depends(people_user)):
    require_flag("FIRST_DATE_IDEAS_ENABLED")
    identity = await social_service.resolve_citizen(alexander_id)
    if identity["user_id"] == user.id or await social_service.is_blocked(user.id,
                                                                         identity["user_id"]):
        raise citizen_not_found()
    return await experience_service.date_ideas(user.id, identity["user_id"])


@people_router.get("/{alexander_id}")
async def person_profile(alexander_id: str, user: User = Depends(people_user)):
    """The full social identity profile: the Phase 5 public profile + people layer."""
    base = await citizen_service.public_profile(alexander_id, viewer_user_id=user.id)
    identity = await social_service.resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    is_self = target_user_id == user.id
    fields = await profile_service.visible_people_fields(target_user_id, user.id)
    viewer_ctx = await matching_service.load_context(user.id)
    target_ctx = await matching_service.load_context(target_user_id, identity=identity)
    visible = base.get("visibility") == "PUBLIC" or is_self
    comparison = matching_service.compare(viewer_ctx, target_ctx) if visible and not is_self \
        else None
    dating = await dating_service.visible_dating(target_user_id, user.id) if visible else None
    starters = matching_service.conversation_starters(
        (comparison or {}).get("common_interests") or [],
        (dating or {}).get("conversation_starters"),
    ) if comparison else []
    if not is_self:
        await profile_service.record_view(user.id, target_user_id)
    return {
        **base,
        "is_demo": bool(identity.get("is_demo")),
        "people": fields,
        "dating": dating,
        "dating_state": await dating_service.dating_state(user.id, target_user_id),
        "viewer_dating_enabled": bool(viewer_ctx.dating),
        "compatibility": comparison,
        "conversation_starters": starters,
        "starters_explained": matching_service.explained_starters(
            viewer_ctx, target_ctx, (dating or {}).get("conversation_starters"))
        if comparison else [],
        "daily_answer": await daily_service.recent_public_answer(target_user_id)
        if visible else None,
        "distance_band": location_service.distance_band(
            discovery_service.approx_km(viewer_ctx, target_ctx)) if visible and not is_self else None,
        "experiences": await experience_service.hosted_by(target_user_id, user.id)
        if visible and config.FEATURE_FLAGS.get("SOCIAL_EXPERIENCES_ENABLED") else [],
        "verified": await profile_service.public_verified(target_user_id) if visible else [],
        "photos": await profile_service.visible_photos(target_user_id, user.id) if visible else [],
        "journey": {
            "connected": (base.get("relationship") or {}).get("connection_status") == "ACCEPTED",
            "requested": (base.get("relationship") or {}).get("connection_status")
            in ("PENDING_OUTGOING", "PENDING_INCOMING"),
            "chatted": bool(await db.conversations.find_one(
                {"pair": pair_key(user.id, target_user_id),
                 "message_count": {"$gt": 0}}, {"_id": 1})) if not is_self else False,
            "common_interest": bool((comparison or {}).get("common_interests")),
            "invited": bool(await db.experience_invitations.find_one(
                {"$or": [{"inviter_user_id": user.id, "invitee_user_id": target_user_id},
                         {"inviter_user_id": target_user_id, "invitee_user_id": user.id}]},
                {"_id": 1})) if not is_self else False,
            "shared_experience": await experience_service.shared_count(user.id, target_user_id)
            if not is_self else 0,
        },
        "completeness": await profile_service.completeness(user.id) if is_self else None,
    }


@people_router.get("/{alexander_id}/chat-context")
async def chat_context(alexander_id: str, user: User = Depends(people_user)):
    """Shared interests, conversation starters and a profile preview for a chat."""
    identity = await social_service.resolve_citizen(alexander_id)
    target_user_id = identity["user_id"]
    if target_user_id != user.id and await social_service.is_blocked(user.id, target_user_id):
        raise citizen_not_found()
    viewer_ctx = await matching_service.load_context(user.id)
    card = await discovery_service.person_card(target_user_id, viewer_ctx)
    dating = await dating_service.visible_dating(target_user_id, user.id)
    common = ((card or {}).get("compatibility") or {}).get("common_interests") or []
    return {
        "person": card,
        "common_interests": common,
        "conversation_starters": matching_service.conversation_starters(
            common, (dating or {}).get("conversation_starters")),
        "starters_explained": matching_service.explained_starters(
            viewer_ctx, await matching_service.load_context(target_user_id),
            (dating or {}).get("conversation_starters")) if card and not card.get("private") else [],
        "in_common": ((card or {}).get("compatibility") or {}).get("in_common") or [],
        "matched": await dating_service.is_matched(user.id, target_user_id),
        "can_invite": await experience_service.can_invite(user.id, target_user_id),
    }


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

def _filters(looking_for, age_min, age_max, location, distance, interests, lifestyle,
             intent, languages, travel, career, education, q, country=None, region=None,
             city=None, destination=None) -> dict:
    if distance and distance.upper() not in discovery_service.DISTANCE_OPTIONS:
        distance = None
    return {k: v for k, v in {
        "looking_for": looking_for, "age_min": age_min, "age_max": age_max,
        "location": location, "distance": distance.upper() if distance else None,
        "interests": interests,
        "lifestyle": lifestyle, "intent": intent, "languages": languages,
        "travel": travel, "career": career, "education": education, "q": q,
        "country": country, "region": region, "city": city, "destination": destination,
    }.items() if v not in (None, "")}


@discover_router.get("")
async def discover_home(mode: str = Query("ALL", max_length=16),
                        user: User = Depends(discovery_user)):
    await _first_discovery(user.id)
    return await discovery_service.sections(user.id, mode=mode.upper())


async def _first_discovery(user_id: str):
    try:
        from ..services import invite_service
        await invite_service.on_first_discovery(user_id)
    except Exception:  # growth tracking must never break Discover
        pass


@discover_router.get("/people")
async def discover_people(
    mode: str = Query("ALL", max_length=16),
    looking_for: str | None = Query(None, max_length=120),
    age_min: int | None = Query(None, ge=18, le=100),
    age_max: int | None = Query(None, ge=18, le=100),
    location: str | None = Query(None, max_length=60),
    distance: str | None = Query(None, max_length=16),
    interests: str | None = Query(None, max_length=300),
    lifestyle: str | None = Query(None, max_length=300),
    intent: str | None = Query(None, max_length=32),
    languages: str | None = Query(None, max_length=200),
    travel: str | None = Query(None, max_length=60),
    career: str | None = Query(None, max_length=60),
    education: str | None = Query(None, max_length=60),
    q: str | None = Query(None, max_length=60),
    country: str | None = Query(None, max_length=60),
    region: str | None = Query(None, max_length=60),
    city: str | None = Query(None, max_length=60),
    destination: str | None = Query(None, max_length=60),
    page: int = Query(1, ge=1),
    page_size: int = Query(config.DISCOVERY_PAGE_SIZE, ge=1, le=30),
    user: User = Depends(discovery_user),
):
    await _first_discovery(user.id)
    filters = _filters(looking_for, age_min, age_max, location, distance, interests, lifestyle,
                       intent, languages, travel, career, education, q, country, region, city,
                       destination)
    return await discovery_service.people(user.id, mode=mode.upper(), filters=filters,
                                          page=page, page_size=page_size)


@discover_router.get("/recommended")
async def discover_recommended(mode: str = Query("ALL", max_length=16),
                               limit: int = Query(8, ge=1, le=24),
                               user: User = Depends(discovery_user)):
    return {"items": await discovery_service.recommended(user.id, mode.upper(), limit)}


@discover_router.get("/nearby")
async def discover_nearby(user: User = Depends(discovery_user)):
    return await discovery_service.nearby(user.id)


@discover_router.get("/world")
async def discover_world(user: User = Depends(discovery_user)):
    return await discovery_service.world_social(user.id)


@discover_router.get("/daily")
async def discover_daily(user: User = Depends(discovery_user)):
    """Today's small, finite set — people, question, experience, place, starter, theme."""
    return await daily_service.daily(user.id)


@discover_router.get("/daily/question")
async def daily_question(user: User = Depends(discovery_user)):
    return await daily_service.question_state(user.id)


@discover_router.post("/daily/answer")
async def daily_answer(payload: DailyAnswerRequest, user: User = Depends(discovery_user)):
    return await daily_service.answer(user.id, payload.answer, payload.show_on_profile)


@discover_router.get("/locations")
async def discover_locations(user: User = Depends(discovery_user)):
    """Country -> region -> city directory plus the viewer's own general location."""
    profile = await profile_service.raw_profile(user.id)
    mine = location_service.resolve(profile)
    return {"directory": location_service.directory(),
            "mine": {k: mine.get(k) for k in ("city", "region", "country")},
            "distance_km_options": config.DISTANCE_KM_OPTIONS,
            "note": "Distances are approximate, city-centre to city-centre. "
                    "Precise location is never used or shared."}


@discover_router.get("/home")
async def discover_dashboard(user: User = Depends(discovery_user)):
    """The people-first home: people, connections, conversations, experiences, world."""
    people = await discovery_service.people(user.id, mode="ALL", page=1, page_size=6)
    connection_docs = await db.relationships.find(
        {"kind": "CONNECTION", "status": "ACCEPTED",
         "$or": [{"actor_user_id": user.id}, {"target_user_id": user.id}]},
    ).sort("responded_at", -1).to_list(6)
    connection_ids = [d["target_user_id"] if d["actor_user_id"] == user.id
                      else d["actor_user_id"] for d in connection_docs]
    conversations = await messaging_service.list_conversations(user.id, page=1, page_size=4) \
        if config.FEATURE_FLAGS.get("MESSAGING_ENABLED") else {"items": []}
    experiences = await experience_service.mine(user.id) \
        if config.FEATURE_FLAGS.get("SOCIAL_EXPERIENCES_ENABLED") else {"upcoming": []}
    invitations = await experience_service.invitations(user.id) \
        if config.FEATURE_FLAGS.get("SOCIAL_EXPERIENCES_ENABLED") else {"items": []}
    world = await db.citizen_world.find_one({"user_id": user.id}) or {}
    city = await db.cities.find_one({"_id": world.get("current_city_id")}, {"name": 1}) \
        if world.get("current_city_id") else None
    pending = await social_service.pending_connection_requests(user.id, limit=20)
    return {
        "daily": await daily_service.daily(user.id),
        "people_for_you": people["items"],
        "viewer_dating_enabled": people["viewer_dating_enabled"],
        "new_connections": await discovery_service.cards_for_ids(connection_ids, user.id),
        "active_conversations": conversations["items"],
        "upcoming_experiences": experiences["upcoming"][:4],
        "experience_invitations": invitations["items"][:4],
        "world": (await discovery_service.world_social(user.id, limit=6))["cities"],
        "completeness": await profile_service.completeness(user.id),
        "stats": {
            "connections": (await social_service.counts(user.id)).get("connections", 0),
            "pending_requests": len(pending),
            "matches": len(await dating_service.match_ids(user.id)),
            "profile_views_week": await profile_service.views_this_week(user.id),
        },
        "digital_life": {
            "current_city": (city or {}).get("name"),
            "has_home": bool(world.get("home_asset_id")),
            "assets": await db.assets.count_documents({"owner_user_id": user.id}),
            "businesses": await db.business_members.count_documents(
                {"user_id": user.id, "status": "ACTIVE"}),
        },
    }


@discover_router.get("/city/{city_id}")
async def discover_city(city_id: str, user: User = Depends(discovery_user)):
    """A city as a social place: people, experiences, places, businesses, activities."""
    return await discovery_service.city_social(user.id, city_id)


@discover_router.post("/pass")
async def discover_pass(payload: InterestRequest, user: User = Depends(discovery_user)):
    return await dating_service.pass_person(user.id, payload.alexander_id)


@discover_router.delete("/pass/{alexander_id}")
async def discover_unpass(alexander_id: str, user: User = Depends(discovery_user)):
    return await dating_service.undo_pass(user.id, alexander_id)


# ---------------------------------------------------------------------------
# Dating profile + matches
# ---------------------------------------------------------------------------

@dating_router.get("/profile")
async def get_dating_profile(user: User = Depends(dating_user)):
    return await dating_service.get_profile(user.id)


@dating_router.post("/profile")
async def create_dating_profile(payload: DatingProfileUpdateRequest, request: Request,
                                user: User = Depends(dating_user)):
    return await dating_service.update_profile(user.id, payload, ip=client_ip(request))


@dating_router.patch("/profile")
async def patch_dating_profile(payload: DatingProfileUpdateRequest, request: Request,
                               user: User = Depends(dating_user)):
    return await dating_service.update_profile(user.id, payload, ip=client_ip(request))


@matches_router.get("")
async def list_matches(user: User = Depends(dating_user)):
    require_flag("MATCHING_ENABLED")
    return await dating_service.matches(user.id)


@matches_router.post("")
async def express_interest(payload: InterestRequest, request: Request,
                           user: User = Depends(dating_user)):
    require_flag("MATCHING_ENABLED")
    return await dating_service.express_interest(user.id, payload.alexander_id,
                                                 ip=client_ip(request))


@matches_router.delete("/{alexander_id}")
async def withdraw_interest(alexander_id: str, request: Request,
                            user: User = Depends(dating_user)):
    return await dating_service.withdraw_interest(user.id, alexander_id, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Experiences (static paths before dynamic ones)
# ---------------------------------------------------------------------------

@experiences_router.get("")
async def browse_experiences(category: str | None = Query(None, max_length=32),
                             city: str | None = Query(None, max_length=64),
                             group: str | None = Query(None, max_length=32),
                             user: User = Depends(experience_user)):
    return await experience_service.browse(user.id, category=category, city=city, group=group)


@experiences_router.post("")
async def create_experience(payload: CreateExperienceRequest, request: Request,
                            user: User = Depends(experience_user)):
    return await experience_service.create(user.id, payload, ip=client_ip(request))


@experiences_router.get("/categories")
async def experience_categories(_: User = Depends(experience_user)):
    return {"categories": [{"value": k, **v} for k, v in config.EXPERIENCE_CATEGORIES.items()],
            "visibility": config.EXPERIENCE_VISIBILITY_OPTIONS}


@experiences_router.get("/mine")
async def my_experiences(user: User = Depends(experience_user)):
    return await experience_service.mine(user.id)


@experiences_router.get("/invitations")
async def my_experience_invitations(user: User = Depends(experience_user)):
    return await experience_service.invitations(user.id)


@experiences_router.post("/invitations/{invitation_id}/accept")
async def accept_experience_invitation(invitation_id: str, request: Request,
                                       user: User = Depends(experience_user)):
    return await experience_service.respond(user.id, invitation_id, "ACCEPT",
                                            ip=client_ip(request))


@experiences_router.post("/invitations/{invitation_id}/decline")
async def decline_experience_invitation(invitation_id: str, request: Request,
                                        user: User = Depends(experience_user)):
    return await experience_service.respond(user.id, invitation_id, "DECLINE",
                                            ip=client_ip(request))


@experiences_router.get("/{experience_id}")
async def experience_detail(experience_id: str, user: User = Depends(experience_user)):
    return await experience_service.detail(user.id, experience_id)


@experiences_router.post("/{experience_id}/join")
async def join_experience(experience_id: str, request: Request,
                          user: User = Depends(experience_user)):
    return await experience_service.join(user.id, experience_id, ip=client_ip(request))


@experiences_router.post("/{experience_id}/leave")
async def leave_experience(experience_id: str, user: User = Depends(experience_user)):
    return await experience_service.leave(user.id, experience_id)


@experiences_router.post("/{experience_id}/cancel")
async def cancel_experience(experience_id: str, request: Request,
                            user: User = Depends(experience_user)):
    return await experience_service.cancel(user.id, experience_id, ip=client_ip(request))


@experiences_router.get("/{experience_id}/chat")
async def experience_chat(experience_id: str, user: User = Depends(experience_user)):
    require_flag("EXPERIENCE_CHAT_ENABLED")
    return await experience_service.group_chat(user.id, experience_id)


@experiences_router.post("/{experience_id}/chat")
async def experience_chat_send(experience_id: str, payload: GroupMessageRequest,
                               user: User = Depends(experience_user)):
    require_flag("EXPERIENCE_CHAT_ENABLED")
    require_flag("MESSAGING_ENABLED")
    return await experience_service.send_group_message(user.id, experience_id, payload.content,
                                                       payload.client_reference)


@experiences_router.delete("/{experience_id}/chat/{message_id}")
async def experience_chat_delete(experience_id: str, message_id: str,
                                 user: User = Depends(experience_user)):
    return await experience_service.delete_group_message(user.id, experience_id, message_id)


@experiences_router.post("/{experience_id}/chat/mute")
async def experience_chat_mute(experience_id: str, payload: ConversationMuteRequest,
                               user: User = Depends(experience_user)):
    return await experience_service.set_group_muted(user.id, experience_id, payload.muted)


@experiences_router.post("/{experience_id}/invite")
async def invite_to_experience(experience_id: str, payload: ExperienceInviteRequest,
                               request: Request, user: User = Depends(experience_user)):
    return await experience_service.invite(user.id, experience_id, payload.alexander_id,
                                           payload.message, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Chat extensions on the existing messaging system
# ---------------------------------------------------------------------------

@chat_router.post("/messages/{message_id}/reactions")
async def react_to_message(message_id: str, payload: MessageReactionRequest,
                           user: User = Depends(get_onboarded_user)):
    require_flag("MESSAGING_ENABLED")
    require_flag("CHAT_REACTIONS_ENABLED")
    return await messaging_service.react(user.id, message_id, payload.emoji)


@chat_router.post("/conversations/{conversation_id}/mute")
async def mute_conversation(conversation_id: str, payload: ConversationMuteRequest,
                            user: User = Depends(get_onboarded_user)):
    require_flag("MESSAGING_ENABLED")
    return await messaging_service.set_muted(user.id, conversation_id, payload.muted)


# ---------------------------------------------------------------------------
# Admin — safety & moderation (never private message content)
# ---------------------------------------------------------------------------

@safety_admin_router.get("/overview")
async def safety_overview(_: User = Depends(get_admin_user)):
    by_reason = {d["_id"]: d["count"] async for d in db.reports.aggregate([
        {"$group": {"_id": "$reason", "count": {"$sum": 1}}}])}
    by_target = {d["_id"]: d["count"] async for d in db.reports.aggregate([
        {"$group": {"_id": "$target_type", "count": {"$sum": 1}}}])}
    most_reported = []
    async for d in db.reports.aggregate([
            {"$match": {"status": {"$in": ["OPEN", "UNDER_REVIEW"]},
                        "reported_user_id": {"$ne": None}}},
            {"$group": {"_id": "$reported_user_id", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}, {"$limit": 10}]):
        most_reported.append({"alexander_id": await social_service.alexander_id_of(d["_id"]),
                              "open_reports": d["count"]})
    from datetime import datetime, timedelta, timezone
    since = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    heavy = []
    async for d in db.relationships.aggregate([
            {"$match": {"kind": {"$in": ["INTEREST", "CONNECTION"]},
                        "updated_at": {"$gte": since}}},
            {"$group": {"_id": "$actor_user_id", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gte": 40}}}, {"$sort": {"count": -1}}, {"$limit": 10}]):
        heavy.append({"alexander_id": await social_service.alexander_id_of(d["_id"]),
                      "actions_24h": d["count"]})
    return {
        "reports": {"by_reason": by_reason, "by_target": by_target,
                    "dating_related": by_target.get("DATING_PROFILE", 0),
                    "open": await db.reports.count_documents({"status": "OPEN"})},
        "blocks": await db.relationships.count_documents({"kind": "BLOCK", "status": "ACTIVE"}),
        "dating_profiles_enabled": await db.dating_profiles.count_documents({"enabled": True}),
        "matches_interest_rows": await db.relationships.count_documents(
            {"kind": "INTEREST", "status": "ACTIVE"}),
        "experiences": {s: await db.experiences.count_documents({"status": s})
                        for s in ("OPEN", "FULL", "CANCELLED", "COMPLETED", "REMOVED")},
        "most_reported": most_reported,
        "suspicious_activity": heavy,
        "privacy_note": "Private message contents are never available to administrators.",
    }


@safety_admin_router.get("/dashboard")
async def safety_dashboard(_: User = Depends(get_admin_user)):
    require_flag("SAFETY_DASHBOARD_ENABLED")
    return await safety_service.overview()


@safety_admin_router.get("/reports")
async def safety_reports(status: str | None = Query(None, max_length=20),
                         reason: str | None = Query(None, max_length=40),
                         target_type: str | None = Query(None, max_length=20),
                         page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100),
                         _: User = Depends(get_admin_user)):
    return await safety_service.list_reports(status=status, reason=reason,
                                             target_type=target_type, page=page,
                                             page_size=page_size)


@safety_admin_router.get("/reports/{report_id}")
async def safety_report_detail(report_id: str, _: User = Depends(get_admin_user)):
    return await safety_service.report_detail(report_id)


@safety_admin_router.patch("/reports/{report_id}/status")
async def safety_report_status(report_id: str, payload: ReportStatusUpdateRequest,
                               request: Request, admin: User = Depends(get_admin_user)):
    return await safety_service.change_status(report_id, payload.status.value,
                                              payload.resolution_note, admin.id,
                                              ip=client_ip(request))


@safety_admin_router.post("/reports/{report_id}/notes")
async def safety_report_note(report_id: str, payload: ReportNoteRequest,
                             admin: User = Depends(get_admin_user)):
    return await safety_service.add_note(report_id, payload.note, admin.id)


@safety_admin_router.post("/reports/{report_id}/actions")
async def safety_report_action(report_id: str, payload: ModerationActionRequest,
                               request: Request, admin: User = Depends(get_admin_user)):
    return await safety_service.take_action(report_id, payload.action, payload.note,
                                            payload.resolve, admin.id, ip=client_ip(request))


@safety_admin_router.get("/experiences")
async def safety_experiences(status: str | None = Query(None, max_length=16),
                             _: User = Depends(get_admin_user)):
    return await experience_service.admin_list(status=status)


@safety_admin_router.post("/experiences/{experience_id}")
async def moderate_experience(experience_id: str, payload: ExperienceModerationRequest,
                              request: Request, admin: User = Depends(get_admin_user)):
    return await experience_service.admin_moderate(experience_id, payload.action, payload.note,
                                                   admin.id, ip=client_ip(request))
