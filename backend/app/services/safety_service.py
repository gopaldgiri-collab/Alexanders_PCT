"""Safety dashboard — social/dating moderation for administrators.

Built on the existing `reports` collection, `report_service` status workflow,
account-status controls and audit trail. Adds only:
  * `reports.internal_notes` (additive array, admin-only), and
  * `moderation_actions` (an append-only log of what moderators did).

Privacy boundary: private message CONTENT is never returned. For message
reports moderators see metadata only (sender, time, status).
"""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from .. import config
from ..db import db
from ..errors import invalid_request, report_not_found
from ..models import NotificationType, ReportStatus, new_id, utcnow_iso
from . import audit_service, notification_service, profile_service, report_service, social_service


def _since(days: int = 0, hours: int = 0) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days, hours=hours)).isoformat()


async def _group(field: str, match: dict | None = None) -> dict:
    pipeline = ([{"$match": match}] if match else []) + [
        {"$group": {"_id": f"${field}", "count": {"$sum": 1}}}]
    return {d["_id"]: d["count"] async for d in db.reports.aggregate(pipeline)}


async def _is_dating_related(doc: dict) -> bool:
    if doc.get("target_type") == "DATING_PROFILE":
        return True
    a, b = doc.get("reporter_user_id"), doc.get("reported_user_id")
    if not a or not b:
        return False
    return bool(await db.relationships.find_one(
        {"kind": "INTEREST", "$or": [{"actor_user_id": a, "target_user_id": b},
                                     {"actor_user_id": b, "target_user_id": a}]}, {"_id": 1}))


async def _log(admin_user_id: str, action: str, *, report_id: str | None = None,
               target_user_id: str | None = None, note: str | None = None,
               metadata: dict | None = None) -> None:
    await db.moderation_actions.insert_one({
        "_id": new_id(), "admin_user_id": admin_user_id, "action": action,
        "report_id": report_id, "target_user_id": target_user_id,
        "note": (note or "")[:500] or None, "metadata": metadata or {},
        "created_at": utcnow_iso(),
    })


async def _action_view(doc: dict) -> dict:
    return {
        "action_id": doc["_id"], "action": doc.get("action"), "report_id": doc.get("report_id"),
        "note": doc.get("note"), "created_at": doc.get("created_at"),
        "admin": await social_service.alexander_id_of(doc["admin_user_id"])
        if doc.get("admin_user_id") else None,
        "target_alexander_id": await social_service.alexander_id_of(doc["target_user_id"])
        if doc.get("target_user_id") else None,
    }


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------

async def overview() -> dict:
    statuses = await report_service.overview()
    by_reason = await _group("reason")
    by_target = await _group("target_type")
    recent = await db.reports.find({}, {"target_type": 1, "reporter_user_id": 1,
                                        "reported_user_id": 1}).sort("created_at", -1).to_list(500)
    dating_related = 0
    for doc in recent:
        if await _is_dating_related(doc):
            dating_related += 1

    suspicious = []
    async for d in db.relationships.aggregate([
            {"$match": {"kind": {"$in": ["INTEREST", "CONNECTION"]},
                        "updated_at": {"$gte": _since(hours=24)}}},
            {"$group": {"_id": "$actor_user_id", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gte": 40}}}, {"$sort": {"count": -1}}, {"$limit": 10}]):
        suspicious.append({"alexander_id": await social_service.alexander_id_of(d["_id"]),
                           "signal": "High volume of requests / interest in 24h",
                           "value": d["count"]})
    async for d in db.reports.aggregate([
            {"$match": {"status": {"$in": ["OPEN", "UNDER_REVIEW"]},
                        "reported_user_id": {"$ne": None}}},
            {"$group": {"_id": "$reported_user_id", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gte": 3}}}, {"$sort": {"count": -1}}, {"$limit": 10}]):
        suspicious.append({"alexander_id": await social_service.alexander_id_of(d["_id"]),
                           "signal": "Multiple open reports", "value": d["count"]})
    async for d in db.relationships.aggregate([
            {"$match": {"kind": "BLOCK", "status": "ACTIVE",
                        "created_at": {"$gte": _since(days=7)}}},
            {"$group": {"_id": "$target_user_id", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gte": 3}}}, {"$sort": {"count": -1}}, {"$limit": 10}]):
        suspicious.append({"alexander_id": await social_service.alexander_id_of(d["_id"]),
                           "signal": "Blocked by several people this week", "value": d["count"]})

    actions = await db.moderation_actions.find({}).sort("created_at", -1).to_list(15)
    return {
        "reports": {
            "total": statuses["reports_total"], "open": statuses["reports_open"],
            "under_review": statuses["reports_under_review"],
            "resolved": statuses["reports_resolved"], "dismissed": statuses["reports_dismissed"],
            "dating_related": dating_related,
            "experience_related": by_target.get("EXPERIENCE", 0),
        },
        "categories": [{"value": k, "label": v, "count": by_reason.get(k, 0)}
                       for k, v in config.SAFETY_REPORT_CATEGORIES.items()],
        "by_target": by_target,
        "blocks": {
            "active": await db.relationships.count_documents({"kind": "BLOCK", "status": "ACTIVE"}),
            "last_7_days": await db.relationships.count_documents(
                {"kind": "BLOCK", "status": "ACTIVE", "created_at": {"$gte": _since(days=7)}}),
        },
        "suspicious_activity": suspicious,
        "recent_actions": [await _action_view(a) for a in actions],
        "privacy_note": "Private message contents are never shown to administrators.",
    }


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

async def list_reports(*, status: str | None = None, reason: str | None = None,
                       target_type: str | None = None, page: int = 1,
                       page_size: int = 25) -> dict:
    query: dict = {}
    if status:
        query["status"] = status.upper()
    if reason:
        query["reason"] = reason.upper()
    if target_type:
        query["target_type"] = target_type.upper()
    page, page_size = max(1, page), max(1, min(page_size, 100))
    total = await db.reports.count_documents(query)
    docs = await db.reports.find(query).sort("created_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    items = []
    for d in docs:
        view = await report_service._view(d, include_reporter=True)
        view["reason_label"] = config.SAFETY_REPORT_CATEGORIES.get(d.get("reason"), d.get("reason"))
        view["dating_related"] = await _is_dating_related(d)
        view["notes_count"] = len(d.get("internal_notes") or [])
        items.append(view)
    return {"items": items, "page": page, "page_size": page_size, "total": total,
            "has_more": (page - 1) * page_size + len(docs) < total,
            "statuses": [s.value for s in ReportStatus],
            "categories": [{"value": k, "label": v}
                           for k, v in config.SAFETY_REPORT_CATEGORIES.items()]}


async def _user_summary(user_id: str | None) -> dict | None:
    if not user_id:
        return None
    user = await db.users.find_one({"_id": user_id}, {"status": 1, "created_at": 1, "role": 1})
    profile = await profile_service.raw_profile(user_id)
    avatar = await db.avatars.find_one({"user_id": user_id}, {"image_url": 1})
    dating = await db.dating_profiles.find_one({"user_id": user_id}, {"enabled": 1,
                                                                      "visibility": 1})
    reports_against = await db.reports.find({"reported_user_id": user_id}) \
        .sort("created_at", -1).to_list(50)
    return {
        "alexander_id": await social_service.alexander_id_of(user_id),
        "avatar_url": (avatar or {}).get("image_url"),
        "account_status": (user or {}).get("status"),
        "joined_at": (user or {}).get("created_at"),
        "headline": profile.get("digital_title"),
        "intro": profile.get("bio"),
        "age": profile_service.age_from(profile.get("birth_date")),
        "age_confirmed": bool(profile.get("birth_date")),
        "location": profile_service.location_label(profile),
        "photos": len(profile.get("photos") or []),
        "dating_enabled": bool((dating or {}).get("enabled")),
        "dating_visibility": (dating or {}).get("visibility"),
        "reports_against": len(reports_against),
        "open_reports_against": sum(1 for r in reports_against
                                    if r.get("status") in ("OPEN", "UNDER_REVIEW")),
        "recent_report_reasons": [r.get("reason") for r in reports_against[:5]],
        "blocked_by_count": await db.relationships.count_documents(
            {"kind": "BLOCK", "status": "ACTIVE", "target_user_id": user_id}),
    }


async def _target_context(doc: dict) -> dict:
    kind = doc.get("target_type")
    target_id = doc.get("target_id")
    if kind == "EXPERIENCE" and target_id:
        exp = await db.experiences.find_one({"_id": target_id})
        if exp:
            return {"type": "EXPERIENCE", "experience_id": exp["_id"], "title": exp.get("title"),
                    "category": exp.get("category"), "status": exp.get("status"),
                    "visibility": exp.get("visibility"), "city_name": exp.get("city_name"),
                    "description": exp.get("description"),
                    "participant_count": exp.get("participant_count")}
    if kind == "MESSAGE" and target_id:
        msg = await db.messages.find_one({"_id": target_id}, {"sender_user_id": 1,
                                                              "created_at": 1, "status": 1})
        if msg:
            # Metadata only — never the message body.
            return {"type": "MESSAGE", "sent_at": msg.get("created_at"),
                    "status": msg.get("status"),
                    "sender": await social_service.alexander_id_of(msg["sender_user_id"]),
                    "content_hidden": True}
    if kind == "BUSINESS" and target_id:
        biz = await db.businesses.find_one({"_id": target_id}, {"name": 1, "status": 1})
        if biz:
            return {"type": "BUSINESS", "name": biz.get("name"), "status": biz.get("status")}
    return {"type": kind}


async def report_detail(report_id: str) -> dict:
    doc = await db.reports.find_one({"_id": report_id})
    if not doc:
        raise report_not_found()
    view = await report_service._view(doc, include_reporter=True)
    notes = []
    for n in doc.get("internal_notes") or []:
        notes.append({**n, "admin": await social_service.alexander_id_of(n.get("admin_user_id"))
                      if n.get("admin_user_id") else None})
        notes[-1].pop("admin_user_id", None)
    actions = await db.moderation_actions.find({"report_id": report_id}) \
        .sort("created_at", -1).to_list(50)
    return {
        **view,
        "reason_label": config.SAFETY_REPORT_CATEGORIES.get(doc.get("reason"), doc.get("reason")),
        "dating_related": await _is_dating_related(doc),
        "reported_user": await _user_summary(doc.get("reported_user_id")),
        "reporter": {"alexander_id": view.get("reporter_alexander_id"),
                     "reports_filed": await db.reports.count_documents(
                         {"reporter_user_id": doc.get("reporter_user_id")})},
        "target": await _target_context(doc),
        "internal_notes": notes,
        "actions": [await _action_view(a) for a in actions],
        "available_actions": ["WARN", "SUSPEND_USER", "RESTORE_USER", "HIDE_DATING_PROFILE",
                              "REMOVE_EXPERIENCE", "NO_ACTION"],
        "statuses": [s.value for s in ReportStatus],
    }


async def change_status(report_id: str, status: str, note: str | None, admin_user_id: str,
                        ip: str | None = None) -> dict:
    try:
        status_enum = ReportStatus(status)
    except ValueError:
        raise invalid_request("Choose a valid status.")
    doc = await db.reports.find_one({"_id": report_id})
    if not doc:
        raise report_not_found()
    await report_service.admin_update(
        report_id, SimpleNamespace(status=status_enum, resolution_note=note), admin_user_id, ip=ip)
    await _log(admin_user_id, f"STATUS_{status_enum.value}", report_id=report_id,
               target_user_id=doc.get("reported_user_id"), note=note)
    return await report_detail(report_id)


async def add_note(report_id: str, note: str, admin_user_id: str) -> dict:
    doc = await db.reports.find_one({"_id": report_id}, {"_id": 1, "reported_user_id": 1})
    if not doc:
        raise report_not_found()
    text = profile_service.clean_text(note, 1000)
    if not text:
        raise invalid_request("Write a note first.")
    await db.reports.update_one({"_id": report_id}, {"$push": {"internal_notes": {
        "note_id": new_id(), "admin_user_id": admin_user_id, "note": text,
        "created_at": utcnow_iso()}}, "$set": {"updated_at": utcnow_iso()}})
    await _log(admin_user_id, "NOTE", report_id=report_id,
               target_user_id=doc.get("reported_user_id"))
    return await report_detail(report_id)


async def take_action(report_id: str, action: str, note: str | None, resolve: bool,
                      admin_user_id: str, ip: str | None = None) -> dict:
    doc = await db.reports.find_one({"_id": report_id})
    if not doc:
        raise report_not_found()
    target_user_id = doc.get("reported_user_id")
    now = utcnow_iso()
    if action in ("WARN", "SUSPEND_USER", "RESTORE_USER", "HIDE_DATING_PROFILE") \
            and not target_user_id:
        raise invalid_request("This report has no reported person.")

    if action == "WARN":
        await notification_service.create(
            recipient_user_id=target_user_id,
            notification_type=NotificationType.SYSTEM.value,
            target_type="SAFETY", target_id=None,
            message="A moderator reviewed a report about recent activity on your account. "
                    "Please be kind and respectful — repeated reports may limit your account.",
            event_key=f"SAFETY_WARN:{report_id}",
        )
    elif action in ("SUSPEND_USER", "RESTORE_USER"):
        user = await db.users.find_one({"_id": target_user_id}, {"status": 1, "role": 1})
        if not user:
            raise invalid_request("The reported account no longer exists.")
        if user.get("role") == "ADMIN":
            raise invalid_request("Administrator accounts cannot be suspended here.")
        new_status = "SUSPENDED" if action == "SUSPEND_USER" else "ACTIVE"
        await db.users.update_one({"_id": target_user_id}, {
            "$set": {"status": new_status, "updated_at": now}, "$inc": {"token_version": 1}})
        if new_status != "ACTIVE":
            await db.sessions.delete_many({"user_id": target_user_id})
        await audit_service.record(
            audit_service.ACCOUNT_STATUS_CHANGED, actor_user_id=admin_user_id,
            target_user_id=target_user_id,
            metadata={"from": user.get("status"), "to": new_status, "report_id": report_id},
            ip=ip)
    elif action == "HIDE_DATING_PROFILE":
        await db.dating_profiles.update_one({"user_id": target_user_id}, {
            "$set": {"enabled": False, "visibility": "HIDDEN", "updated_at": now}})
    elif action == "REMOVE_EXPERIENCE":
        if doc.get("target_type") != "EXPERIENCE" or not doc.get("target_id"):
            raise invalid_request("This report is not about an experience.")
        from . import experience_service
        await experience_service.admin_moderate(doc["target_id"], "REMOVE", note,
                                                admin_user_id, ip=ip)

    await _log(admin_user_id, action, report_id=report_id, target_user_id=target_user_id,
               note=note)
    await audit_service.record("SAFETY_ACTION", actor_user_id=admin_user_id,
                               target_user_id=target_user_id,
                               metadata={"report_id": report_id, "action": action}, ip=ip)
    if resolve:
        await report_service.admin_update(
            report_id, SimpleNamespace(status=ReportStatus.RESOLVED, resolution_note=note),
            admin_user_id, ip=ip)
    elif doc.get("status") == ReportStatus.OPEN.value:
        await report_service.admin_update(
            report_id, SimpleNamespace(status=ReportStatus.UNDER_REVIEW, resolution_note=None),
            admin_user_id, ip=ip)
    return await report_detail(report_id)
