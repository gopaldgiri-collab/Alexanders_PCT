"""Basic reporting and the moderation foundation.

Deliberately simple: no moderation AI, no arbitrary database editing tools and
no general "admin can read every message" capability. Admins see that a target
was reported, not its private content.
"""
import logging

from .. import config
from ..db import db
from ..errors import invalid_report_target, report_not_found, self_interaction
from ..models import (
    NotificationType, Report, ReportReason, ReportStatus, ReportTargetType, utcnow_iso,
)
from . import audit_service, notification_service, social_service

logger = logging.getLogger("alexander.reports")


async def create_report(reporter_user_id: str, payload, ip: str | None = None) -> dict:
    target_type = payload.target_type.value if hasattr(payload.target_type, "value") \
        else str(payload.target_type)
    reason = payload.reason.value if hasattr(payload.reason, "value") else str(payload.reason)

    reported_user_id = None
    target_id = payload.target_id

    if target_type in (ReportTargetType.CITIZEN.value, ReportTargetType.PROFILE.value,
                       ReportTargetType.DATING_PROFILE.value):
        if not payload.alexander_id:
            raise invalid_report_target("Choose the citizen you want to report.")
        identity = await social_service.resolve_citizen(payload.alexander_id)
        reported_user_id = identity["user_id"]
        target_id = payload.alexander_id
    elif target_type == ReportTargetType.MESSAGE.value:
        if not target_id:
            raise invalid_report_target("Choose the message you want to report.")
        message = await db.messages.find_one({"_id": target_id}, {"conversation_id": 1,
                                                                 "sender_user_id": 1})
        if not message:
            raise invalid_report_target("This message does not exist.")
        conversation = await db.conversations.find_one(
            {"_id": message["conversation_id"], "participant_user_ids": reporter_user_id},
            {"_id": 1},
        )
        if not conversation:
            raise invalid_report_target("This message does not exist.")
        reported_user_id = message["sender_user_id"]
    elif target_type == ReportTargetType.ACTIVITY.value:
        if not target_id:
            raise invalid_report_target("Choose the activity you want to report.")
        activity = await db.activity_events.find_one({"_id": target_id}, {"actor_user_id": 1})
        if not activity:
            raise invalid_report_target("This activity does not exist.")
        reported_user_id = activity["actor_user_id"]
    elif target_type == ReportTargetType.BUSINESS.value:
        # Phase 7 — the report is attached to the business and to its founder,
        # so moderation uses the same queue and the same privacy boundaries.
        if not target_id:
            raise invalid_report_target("Choose the business you want to report.")
        business = await db.businesses.find_one(
            {"_id": target_id}, {"founder_user_id": 1, "name": 1, "business_code": 1}
        )
        if not business:
            raise invalid_report_target("This business does not exist.")
        reported_user_id = business["founder_user_id"]
    elif target_type == ReportTargetType.EXPERIENCE.value:
        if not target_id:
            raise invalid_report_target("Choose the experience you want to report.")
        experience = await db.experiences.find_one({"_id": target_id}, {"host_user_id": 1})
        if not experience:
            raise invalid_report_target("This experience does not exist.")
        reported_user_id = experience["host_user_id"]
    else:
        raise invalid_report_target()

    if reported_user_id == reporter_user_id:
        raise self_interaction("You cannot report yourself.")

    report = Report(
        reporter_user_id=reporter_user_id,
        reported_user_id=reported_user_id,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
        description=(payload.description or "").strip()[:1000] or None,
    )
    await db.reports.insert_one(report.to_mongo())
    await audit_service.record(
        audit_service.REPORT_CREATED, actor_user_id=reporter_user_id,
        target_user_id=reported_user_id,
        metadata={"report_id": report.id, "target_type": target_type, "reason": reason}, ip=ip,
    )
    return {"report_id": report.id, "status": report.status,
            "message": "Thank you. The Alexander moderation team will review this report."}


async def _view(doc: dict, *, include_reporter: bool = False) -> dict:
    view = {
        "report_id": doc["_id"],
        "target_type": doc.get("target_type"),
        "target_id": doc.get("target_id"),
        "reason": doc.get("reason"),
        "description": doc.get("description"),
        "status": doc.get("status"),
        "created_at": doc.get("created_at"),
        "resolved_at": doc.get("resolved_at"),
        "resolution_note": doc.get("resolution_note"),
        "reported_alexander_id": await social_service.alexander_id_of(doc["reported_user_id"])
        if doc.get("reported_user_id") else None,
    }
    if include_reporter:
        view["reporter_alexander_id"] = await social_service.alexander_id_of(
            doc["reporter_user_id"]
        )
    return view


async def my_reports(user_id: str, limit: int = 50) -> dict:
    docs = await db.reports.find({"reporter_user_id": user_id}) \
        .sort("created_at", -1).to_list(limit)
    return {"reports": [await _view(d) for d in docs],
            "reasons": [r.value for r in ReportReason]}


async def admin_list(*, status: str | None = None, page: int = 1, page_size: int = 25) -> dict:
    page = max(1, page)
    page_size = max(1, min(page_size, 100))
    query: dict = {}
    if status:
        query["status"] = status.upper()
    total = await db.reports.count_documents(query)
    docs = await db.reports.find(query).sort("created_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    return {
        "items": [await _view(d, include_reporter=True) for d in docs],
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": (page - 1) * page_size + len(docs) < total,
        "statuses": [s.value for s in ReportStatus],
    }


async def admin_update(report_id: str, payload, admin_user_id: str,
                       ip: str | None = None) -> dict:
    doc = await db.reports.find_one({"_id": report_id})
    if not doc:
        raise report_not_found()

    status = payload.status.value if hasattr(payload.status, "value") else str(payload.status)
    now = utcnow_iso()
    updates = {
        "status": status,
        "handled_by_user_id": admin_user_id,
        "resolution_note": (payload.resolution_note or "").strip()[:500] or None,
        "updated_at": now,
    }
    if status in (ReportStatus.RESOLVED.value, ReportStatus.DISMISSED.value):
        updates["resolved_at"] = now
    await db.reports.update_one({"_id": report_id}, {"$set": updates})

    await notification_service.create(
        recipient_user_id=doc["reporter_user_id"],
        notification_type=NotificationType.REPORT_UPDATE.value,
        target_type="REPORT", target_id=report_id,
        message=f"Your report has been marked {status.replace('_', ' ').lower()}.",
        event_key=f"REPORT_UPDATE:{report_id}:{status}",
    )
    await audit_service.record(
        audit_service.REPORT_STATUS_CHANGED, actor_user_id=admin_user_id,
        target_user_id=doc.get("reported_user_id"),
        metadata={"report_id": report_id, "from": doc.get("status"), "to": status}, ip=ip,
    )
    return await _view(await db.reports.find_one({"_id": report_id}), include_reporter=True)


async def overview() -> dict:
    return {
        "reports_total": await db.reports.count_documents({}),
        "reports_open": await db.reports.count_documents({"status": ReportStatus.OPEN.value}),
        "reports_under_review": await db.reports.count_documents(
            {"status": ReportStatus.UNDER_REVIEW.value}),
        "reports_resolved": await db.reports.count_documents(
            {"status": ReportStatus.RESOLVED.value}),
        "reports_dismissed": await db.reports.count_documents(
            {"status": ReportStatus.DISMISSED.value}),
    }


_ = config  # configuration-driven limits live in config.py
