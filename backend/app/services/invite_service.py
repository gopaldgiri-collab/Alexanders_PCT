"""Personal invite links — measuring organic growth, nothing more.

- One random, unguessable code per member (no email/phone/ids encoded).
- Events: GENERATED, OPENED, SIGNUP_STARTED, SIGNUP_COMPLETED, ONBOARDED.
- Only aggregate counts are ever returned to the inviter; invitee identities stay private.
- No rewards, credits or ALEX are granted (explicitly out of scope).
"""
import secrets

from pymongo.errors import DuplicateKeyError

from ..db import db
from ..models import Invite, InviteEvent

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O/1/I/L
CODE_LENGTH = 8
EVENTS = ("GENERATED", "OPENED", "SIGNUP_STARTED", "SIGNUP_COMPLETED", "ONBOARDED")


def _new_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def normalize(code: str | None) -> str:
    return (code or "").strip().upper()[:16]


async def _record(invite: dict, event: str, *, visitor: str | None = None,
                  invitee_user_id: str | None = None) -> bool:
    doc = InviteEvent(code=invite["code"], inviter_user_id=invite["user_id"], event=event,
                      visitor=visitor, invitee_user_id=invitee_user_id).to_mongo()
    await db.invite_events.insert_one(doc)
    return True


async def get_or_create(user_id: str) -> dict:
    existing = await db.invites.find_one({"user_id": user_id})
    if existing:
        return existing
    for _ in range(5):
        invite = Invite(user_id=user_id, code=_new_code()).to_mongo()
        try:
            await db.invites.insert_one(invite)
        except DuplicateKeyError:
            again = await db.invites.find_one({"user_id": user_id})
            if again:
                return again
            continue
        await _record(invite, "GENERATED")
        return invite
    raise RuntimeError("Could not allocate an invite code")


async def find(code: str) -> dict | None:
    code = normalize(code)
    if len(code) != CODE_LENGTH:
        return None
    return await db.invites.find_one({"code": code})


async def stats(code: str) -> dict:
    rows = [r async for r in db.invite_events.aggregate([
        {"$match": {"code": code}}, {"$group": {"_id": "$event", "n": {"$sum": 1}}}])]
    counts = {r["_id"]: r["n"] for r in rows}
    return {"opened": counts.get("OPENED", 0), "signup_started": counts.get("SIGNUP_STARTED", 0),
            "signup_completed": counts.get("SIGNUP_COMPLETED", 0), "onboarded": counts.get("ONBOARDED", 0)}


async def my_invite(user_id: str) -> dict:
    invite = await get_or_create(user_id)
    return {"code": invite["code"], "path": f"/join/{invite['code']}", "stats": await stats(invite["code"]),
            "note": "Counts only — who joined through your link stays private. Invites don't earn rewards."}


async def track_visitor_event(code: str, event: str, visitor: str) -> bool:
    """OPENED / SIGNUP_STARTED, de-duplicated per anonymous visitor token."""
    invite = await find(code)
    if not invite or event not in ("OPENED", "SIGNUP_STARTED"):
        return False
    if await db.invite_events.find_one({"code": invite["code"], "event": event, "visitor": visitor}):
        return True
    return await _record(invite, event, visitor=visitor)


async def claim(user_id: str, code: str) -> dict:
    """Attribute a brand-new account to an invite once. Self-invites are ignored."""
    invite = await find(code)
    if not invite or invite["user_id"] == user_id:
        return {"claimed": False}
    user = await db.users.find_one({"_id": user_id}, {"invited_by_code": 1, "onboarding_status": 1})
    if not user or user.get("invited_by_code"):
        return {"claimed": False}
    if user.get("onboarding_status") == "COMPLETED":
        return {"claimed": False}  # only new sign-ups count
    res = await db.users.update_one({"_id": user_id, "invited_by_code": {"$exists": False}},
                                    {"$set": {"invited_by_code": invite["code"]}})
    if res.modified_count:
        await _record(invite, "SIGNUP_COMPLETED", invitee_user_id=user_id)
    return {"claimed": bool(res.modified_count)}


async def on_onboarded(user_id: str):
    user = await db.users.find_one({"_id": user_id}, {"invited_by_code": 1})
    code = (user or {}).get("invited_by_code")
    if not code:
        return
    if await db.invite_events.find_one({"invitee_user_id": user_id, "event": "ONBOARDED"}):
        return
    invite = await db.invites.find_one({"code": code})
    if invite:
        await _record(invite, "ONBOARDED", invitee_user_id=user_id)


async def admin_summary() -> dict:
    rows = [r async for r in db.invite_events.aggregate([
        {"$group": {"_id": "$event", "n": {"$sum": 1}}}])]
    counts = {r["_id"]: r["n"] for r in rows}
    return {e.lower(): counts.get(e, 0) for e in EVENTS}


# ---------------------------------------------------------------------------
# Funnel extensions: SHARED (top) and FIRST_DISCOVERY (bottom). Same event store.
# ---------------------------------------------------------------------------
FUNNEL = ("SHARED", "OPENED", "SIGNUP_STARTED", "SIGNUP_COMPLETED", "ONBOARDED", "FIRST_DISCOVERY")
SHARE_LIMIT_PER_DAY = 50


async def record_shared(user_id: str, channel: str | None = None) -> bool:
    from datetime import datetime, timedelta, timezone
    invite = await get_or_create(user_id)
    since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    if await db.invite_events.count_documents({"code": invite["code"], "event": "SHARED",
                                               "created_at": {"$gte": since}}) >= SHARE_LIMIT_PER_DAY:
        return False
    return await _record(invite, "SHARED", visitor=(channel or "share")[:16])


async def on_first_discovery(user_id: str):
    """Invited member reached Discover for the first time (recorded once)."""
    user = await db.users.find_one({"_id": user_id}, {"invited_by_code": 1, "invite_first_discovery": 1})
    if not user or not user.get("invited_by_code") or user.get("invite_first_discovery"):
        return
    res = await db.users.update_one({"_id": user_id, "invite_first_discovery": {"$ne": True}},
                                    {"$set": {"invite_first_discovery": True}})
    invite = await db.invites.find_one({"code": user["invited_by_code"]})
    if res.modified_count and invite:
        await _record(invite, "FIRST_DISCOVERY", invitee_user_id=user_id)


async def welcome(user_id: str) -> dict:
    """After sign-up: suggest (never auto-connect) the inviter, only if public and interactable."""
    from . import social_service
    from ..routers.public import _public_inviter
    user = await db.users.find_one({"_id": user_id}, {"invited_by_code": 1, "invite_welcome_dismissed": 1})
    if not user or not user.get("invited_by_code") or user.get("invite_welcome_dismissed"):
        return {"show": False}
    invite = await db.invites.find_one({"code": user["invited_by_code"]})
    if not invite or invite["user_id"] == user_id or \
            await social_service.is_blocked(user_id, invite["user_id"]):
        return {"show": False}
    inviter = await _public_inviter(invite["user_id"])
    return {"show": True, "inviter": inviter}


async def dismiss_welcome(user_id: str):
    await db.users.update_one({"_id": user_id}, {"$set": {"invite_welcome_dismissed": True}})
    return {"show": False}


async def insights(days: int) -> dict:
    """Aggregate daily counts per funnel step. Numbers only — no identities."""
    from datetime import datetime, timedelta, timezone
    days = days if days in (7, 30, 90) else 30
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=days - 1)
    rows = [r async for r in db.invite_events.aggregate([
        {"$match": {"created_at": {"$gte": start.isoformat()}, "event": {"$in": list(FUNNEL)}}},
        {"$group": {"_id": {"day": {"$substr": ["$created_at", 0, 10]}, "event": "$event"}, "n": {"$sum": 1}}},
    ])]
    by = {(r["_id"]["day"], r["_id"]["event"]): r["n"] for r in rows}
    series = []
    for i in range(days):
        d = (start + timedelta(days=i)).isoformat()
        series.append({"day": d, **{e.lower(): by.get((d, e), 0) for e in FUNNEL}})
    totals = {e.lower(): sum(s[e.lower()] for s in series) for e in FUNNEL}
    return {"days": days, "funnel": [e.lower() for e in FUNNEL], "series": series, "totals": totals,
            "invites_generated": await db.invites.count_documents({}),
            "note": "Aggregate counts only. Individual inviters and invitees are never shown."}
