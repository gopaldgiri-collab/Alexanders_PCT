"""The Alexander Work Market: services and digital work (never asset ownership).

ALEX only ever moves through the Phase 2 economy service: the employer's budget
is locked with `economy_service.lock`, and approval unlocks and settles it with
`debit` + `credit` under idempotent keys. There is no second wallet, balance or
ledger here.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    already_applied, application_not_found, forbidden, invalid_request, review_exists,
    work_invalid_state, work_limit_reached, work_not_found, work_not_open,
    work_order_not_found,
)
from ..models import (
    NotificationType, TransactionType, WorkApplication, WorkListing, WorkOrder, WorkReview,
    utcnow_iso,
)
from ..security import rate_limit
from . import audit_service, career_service, economy_service

logger = logging.getLogger("alexander.work")


def limit(action: str, user_id: str):
    rule = config.WORK_RATE_LIMITS.get(action)
    if rule:
        rate_limit(f"work:{action}:{user_id}", limit=rule[0], window_seconds=rule[1])


async def _alexander_id(user_id: str) -> str | None:
    doc = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    return doc.get("alexander_id") if doc else None


async def _notify(user_id: str, message: str, *, event_key: str, target_id: str | None = None,
                  actor_user_id: str | None = None):
    try:
        from . import notification_service
        await notification_service.create(
            recipient_user_id=user_id, notification_type=NotificationType.SYSTEM.value,
            actor_user_id=actor_user_id, target_type="WORK", target_id=target_id,
            message=message, event_key=event_key,
        )
    except Exception:  # pragma: no cover
        pass


async def _activity(user_id: str, event_type: str, message: str, metadata: dict | None = None):
    try:
        from . import activity_service
        await activity_service.record(user_id, event_type, message=message,
                                      metadata=metadata or {}, visibility="PUBLIC")
    except Exception:  # pragma: no cover
        pass


# ---------------------------------------------------------------------------
# Phase 7 — business-backed employers (additive; citizen work is unchanged)
# ---------------------------------------------------------------------------

def payer_account(doc: dict) -> str:
    """Account that funds escrow and payment.

    A business-backed listing pays from the business treasury; a citizen
    listing pays from the employing citizen's wallet. Both are the same
    Phase 2 economy.
    """
    return doc.get("payer_account_id") or doc["employer_user_id"]


async def can_act_as_employer(doc: dict, user_id: str, permission: str) -> bool:
    """Employer-side authorization for citizen and business-backed work."""
    business_id = doc.get("employer_business_id")
    if business_id:
        from . import business_service
        try:
            await business_service.require_permission(business_id, user_id, permission)
            return True
        except Exception:
            return False
    return doc.get("employer_user_id") == user_id


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------

async def listing_view(doc: dict, viewer_user_id: str | None = None) -> dict:
    mine = viewer_user_id == doc.get("employer_user_id")
    application = None
    if viewer_user_id and not mine:
        application = await db.work_applications.find_one(
            {"listing_id": doc["_id"], "worker_user_id": viewer_user_id},
            {"status": 1},
        )
    return {
        "listing_id": doc["_id"],
        "work_type": doc.get("work_type"),
        "title": doc.get("title"),
        "description": doc.get("description"),
        "skills": [
            {"skill_code": code, "label": career_service.skill_label(code)}
            for code in (doc.get("skills") or [])
        ],
        "reward": doc.get("reward"),
        "currency": doc.get("currency", config.CURRENCY_CODE),
        "status": doc.get("status"),
        "remote": bool(doc.get("remote", True)),
        "city": doc.get("city_name"),
        "city_id": doc.get("city_id"),
        "duration_days": doc.get("duration_days"),
        "applications": doc.get("application_count", 0),
        "employer_alexander_id": doc.get("employer_alexander_id"),
        "employer_type": doc.get("employer_type", "CITIZEN"),
        "employer_business_id": doc.get("employer_business_id"),
        "employer_business_code": doc.get("employer_business_code"),
        "employer_display": doc.get("employer_display") or doc.get("employer_alexander_id"),
        "salary_period": doc.get("salary_period"),
        "is_mine": mine,
        "my_application_status": (application or {}).get("status"),
        "work_order_id": doc.get("work_order_id"),
        "created_at": doc.get("created_at"),
    }


def order_view(doc: dict, viewer_user_id: str) -> dict:
    return {
        "work_order_id": doc["_id"],
        "listing_id": doc.get("listing_id"),
        "title": doc.get("title"),
        "work_type": doc.get("work_type"),
        "reward": doc.get("reward"),
        "currency": doc.get("currency", config.CURRENCY_CODE),
        "status": doc.get("status"),
        "role": "EMPLOYER" if doc.get("employer_user_id") == viewer_user_id else "WORKER",
        "employer_type": doc.get("employer_type", "CITIZEN"),
        "employer_business_id": doc.get("employer_business_id"),
        "employer_display": doc.get("employer_display"),
        "submission": doc.get("submission"),
        "submitted_at": doc.get("submitted_at"),
        "approved_at": doc.get("approved_at"),
        "rejection_reason": doc.get("rejection_reason"),
        "xp_awarded": doc.get("xp_awarded", 0),
        "created_at": doc.get("created_at"),
    }


# ---------------------------------------------------------------------------
# Listings
# ---------------------------------------------------------------------------

async def create_listing(employer_user_id: str, payload, ip: str | None = None) -> dict:
    work_type = (payload.work_type or "TASK").upper()
    if work_type not in config.WORK_TYPES:
        raise invalid_request("Choose a valid work type.")
    reward = economy_service.parse_amount(payload.reward)
    if reward < config.WORK_MIN_REWARD_ALEX or reward > config.WORK_MAX_REWARD_ALEX:
        raise invalid_request(
            f"The reward must be between {config.WORK_MIN_REWARD_ALEX:,} and "
            f"{config.WORK_MAX_REWARD_ALEX:,} ALEX."
        )
    # Phase 7: a listing may be posted by a business the citizen is authorized
    # to act for. The Work Market itself is not duplicated.
    business = None
    business_id = getattr(payload, "business_id", None)
    if business_id:
        from . import business_service
        if not config.FEATURE_FLAGS.get("BUSINESS_HIRING_ENABLED"):
            raise invalid_request("Business hiring is not available right now.")
        business, _member = await business_service.require_permission(
            business_id, employer_user_id, "MANAGE_WORK")
        business_service.require_operating(business)
        if reward > config.BUSINESS_MAX_SALARY_ALEX:
            raise invalid_request(
                f"A business opportunity can offer at most "
                f"{config.BUSINESS_MAX_SALARY_ALEX:,} ALEX."
            )
        open_count = await db.work_listings.count_documents(
            {"employer_business_id": business_id,
             "status": {"$in": ["OPEN", "IN_PROGRESS"]}}
        )
        if open_count >= config.BUSINESS_MAX_OPEN_LISTINGS:
            raise work_limit_reached(config.BUSINESS_MAX_OPEN_LISTINGS)
    else:
        open_count = await db.work_listings.count_documents(
            {"employer_user_id": employer_user_id, "status": {"$in": ["OPEN", "IN_PROGRESS"]}}
        )
        if open_count >= config.WORK_MAX_OPEN_LISTINGS:
            raise work_limit_reached(config.WORK_MAX_OPEN_LISTINGS)

    skills = [s.upper() for s in (payload.skills or [])
              if s.upper() in career_service.SKILL_LOOKUP][:6]
    city_name = None
    city_id = None
    if payload.city_id:
        city = await db.cities.find_one({"_id": payload.city_id}, {"name": 1})
        if not city:
            raise invalid_request("Choose a city that exists in the Alexander world.")
        city_id, city_name = city["_id"], city.get("name")

    listing = WorkListing(
        employer_user_id=employer_user_id,
        employer_alexander_id=await _alexander_id(employer_user_id),
        work_type=work_type,
        title=" ".join(payload.title.split()),
        description=(payload.description or "").strip() or None,
        skills=skills,
        reward=str(reward),
        currency=config.CURRENCY_CODE,
        status="OPEN",
        remote=bool(payload.remote) if not city_id else False,
        city_id=city_id,
        city_name=city_name,
        duration_days=int(payload.duration_days),
        salary_period=(getattr(payload, "salary_period", None) or "").upper() or None,
    )
    if business:
        listing.employer_type = "BUSINESS"
        listing.employer_business_id = business["_id"]
        listing.employer_business_code = business.get("business_code")
        listing.employer_display = business.get("name")
        listing.payer_account_id = business["_id"]
    else:
        listing.payer_account_id = employer_user_id
        listing.employer_display = listing.employer_alexander_id
    await db.work_listings.insert_one(listing.to_mongo())
    await audit_service.record(
        audit_service.WORK_CREATED, actor_user_id=employer_user_id,
        metadata={"listing_id": listing.id, "work_type": work_type, "reward": str(reward)}, ip=ip,
    )
    await career_service.sync_achievements(employer_user_id)
    if business:
        from . import business_service
        await business_service.on_work_created(
            business["_id"], await db.work_listings.find_one({"_id": listing.id}),
            employer_user_id,
        )
    else:
        await _activity(employer_user_id, "WORK_CREATED", f"Posted work: {listing.title}",
                        {"listing_id": listing.id})
    return await listing_view(await db.work_listings.find_one({"_id": listing.id}),
                              employer_user_id)


async def search_listings(viewer_user_id: str, *, q: str | None = None,
                          work_type: str | None = None, skill: str | None = None,
                          city: str | None = None, status: str = "OPEN",
                          page: int = 1, page_size: int = config.WORK_PAGE_SIZE) -> dict:
    import re

    page = max(1, page)
    page_size = max(1, min(page_size, config.WORK_PAGE_MAX_SIZE))
    query: dict = {"status": status.upper() if status else "OPEN"}
    if q:
        pattern = {"$regex": re.escape(q.strip()[:60]), "$options": "i"}
        query["$or"] = [{"title": pattern}, {"description": pattern}]
    if work_type and work_type.upper() in config.WORK_TYPES:
        query["work_type"] = work_type.upper()
    if skill and skill.upper() in career_service.SKILL_LOOKUP:
        query["skills"] = skill.upper()
    if city:
        query["city_id"] = city

    total = await db.work_listings.count_documents(query)
    docs = await db.work_listings.find(query).sort("created_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    return {
        "items": [await listing_view(d, viewer_user_id) for d in docs],
        "page": page, "page_size": page_size, "total": total,
        "has_more": (page - 1) * page_size + len(docs) < total,
        "work_types": config.WORK_TYPES,
        "disclaimer": config.WORK_DISCLAIMER,
    }


async def get_listing(listing_id: str, viewer_user_id: str) -> dict:
    doc = await db.work_listings.find_one({"_id": listing_id})
    if not doc:
        raise work_not_found()
    view = await listing_view(doc, viewer_user_id)
    if doc["employer_user_id"] == viewer_user_id:
        applications = await db.work_applications.find({"listing_id": listing_id}) \
            .sort("created_at", -1).to_list(50)
        view["applicants"] = [
            {"application_id": a["_id"], "alexander_id": a.get("worker_alexander_id"),
             "message": a.get("message"), "status": a.get("status"),
             "created_at": a.get("created_at"),
             "reputation": await career_service.reputation(a["worker_user_id"])}
            for a in applications
        ]
    return view


async def city_work_summary(city_id: str) -> dict:
    base = {"city_id": city_id, "status": "OPEN"}
    return {
        "opportunities": await db.work_listings.count_documents(base),
        "projects": await db.work_listings.count_documents({**base, "work_type": "PROJECT"}),
        "contracts": await db.work_listings.count_documents({**base, "work_type": "CONTRACT"}),
    }


# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------

async def apply(worker_user_id: str, listing_id: str, payload, ip: str | None = None) -> dict:
    listing = await db.work_listings.find_one({"_id": listing_id})
    if not listing:
        raise work_not_found()
    if listing["employer_user_id"] == worker_user_id:
        raise invalid_request("You cannot apply for your own work.")
    if listing.get("status") != "OPEN":
        raise work_not_open()

    application = WorkApplication(
        listing_id=listing_id,
        worker_user_id=worker_user_id,
        worker_alexander_id=await _alexander_id(worker_user_id),
        employer_user_id=listing["employer_user_id"],
        employer_business_id=listing.get("employer_business_id"),
        message=(payload.message or "").strip()[:500] or None,
    )
    try:
        await db.work_applications.insert_one(application.to_mongo())
    except DuplicateKeyError:
        raise already_applied()
    await db.work_listings.update_one({"_id": listing_id}, {"$inc": {"application_count": 1}})
    await audit_service.record(
        audit_service.WORK_APPLICATION_CREATED, actor_user_id=worker_user_id,
        target_user_id=listing["employer_user_id"],
        metadata={"listing_id": listing_id, "application_id": application.id}, ip=ip,
    )
    if listing.get("employer_business_id"):
        from . import business_service
        await business_service.notify_owners(
            listing["employer_business_id"],
            f"{application.worker_alexander_id} applied for {listing.get('title')}.",
            event_key=f"WORK_APPLICATION:{application.id}", actor_user_id=worker_user_id,
        )
    else:
        await _notify(listing["employer_user_id"],
                      f"{application.worker_alexander_id} applied for {listing.get('title')}.",
                      event_key=f"WORK_APPLICATION:{application.id}", target_id=listing_id,
                      actor_user_id=worker_user_id)
    await career_service.sync_achievements(worker_user_id)
    return {"application_id": application.id, "status": application.status}


async def withdraw_application(worker_user_id: str, application_id: str,
                               ip: str | None = None) -> dict:
    doc = await db.work_applications.find_one({"_id": application_id})
    if not doc or doc["worker_user_id"] != worker_user_id:
        raise application_not_found()
    if doc.get("status") not in ("APPLIED", "SHORTLISTED"):
        raise work_invalid_state("This application can no longer be withdrawn.")
    now = utcnow_iso()
    await db.work_applications.update_one(
        {"_id": application_id},
        {"$set": {"status": "WITHDRAWN", "responded_at": now, "updated_at": now}},
    )
    await audit_service.record(
        audit_service.WORK_APPLICATION_WITHDRAWN, actor_user_id=worker_user_id,
        metadata={"application_id": application_id}, ip=ip,
    )
    return {"application_id": application_id, "status": "WITHDRAWN"}


async def accept_application(employer_user_id: str, application_id: str,
                             ip: str | None = None) -> dict:
    """Accepts a worker and locks the employer's budget using the economy service."""
    application = await db.work_applications.find_one({"_id": application_id})
    if not application:
        raise application_not_found()
    if application.get("status") not in ("APPLIED", "SHORTLISTED"):
        raise work_invalid_state("This application is no longer active.")
    listing = await db.work_listings.find_one({"_id": application["listing_id"]})
    if not listing or listing.get("status") != "OPEN":
        raise work_not_open()
    if not await can_act_as_employer(listing, employer_user_id, "MANAGE_WORK"):
        raise application_not_found()

    reward = economy_service.parse_amount(listing["reward"])
    order = WorkOrder(
        listing_id=listing["_id"], application_id=application_id,
        employer_user_id=listing["employer_user_id"],
        worker_user_id=application["worker_user_id"],
        work_type=listing.get("work_type", "TASK"), title=listing.get("title"),
        reward=str(reward), currency=config.CURRENCY_CODE, status="IN_PROGRESS",
        city_id=listing.get("city_id"),
        employer_type=listing.get("employer_type", "CITIZEN"),
        employer_business_id=listing.get("employer_business_id"),
        employer_display=listing.get("employer_display"),
        payer_account_id=payer_account(listing),
    )
    # Escrow: existing wallet locking. No new money system. A business-backed
    # engagement locks the business treasury instead of a citizen wallet.
    await economy_service.lock(
        payer_account(listing), reward, idempotency_key=f"work:{order.id}:lock",
        reference_type="WORK_ORDER", reference_id=order.id,
        description=f"Escrow for work: {order.title}",
    )
    order.escrow_locked = True
    await db.work_orders.insert_one(order.to_mongo())

    now = utcnow_iso()
    await db.work_applications.update_one(
        {"_id": application_id},
        {"$set": {"status": "ACCEPTED", "responded_at": now, "updated_at": now}},
    )
    await db.work_applications.update_many(
        {"listing_id": listing["_id"], "_id": {"$ne": application_id},
         "status": {"$in": ["APPLIED", "SHORTLISTED"]}},
        {"$set": {"status": "REJECTED", "responded_at": now, "updated_at": now}},
    )
    await db.work_listings.update_one(
        {"_id": listing["_id"]},
        {"$set": {"status": "IN_PROGRESS", "accepted_application_id": application_id,
                  "work_order_id": order.id, "escrow_locked": True, "closed_at": now,
                  "updated_at": now}},
    )
    if order.employer_business_id:
        from . import business_service
        await business_service.record_event(
            order.employer_business_id, "BUSINESS_WORK_ACCEPTED",
            actor_user_id=employer_user_id, target_user_id=order.worker_user_id,
            message=f"Engaged a citizen for {order.title}",
            metadata={"work_order_id": order.id, "reward": str(reward)},
        )
    await audit_service.record(
        audit_service.WORK_ACCEPTED, actor_user_id=employer_user_id,
        target_user_id=order.worker_user_id,
        metadata={"work_order_id": order.id, "reward": str(reward)}, ip=ip,
    )
    await _notify(order.worker_user_id,
                  f"You were selected for {order.title}.",
                  event_key=f"WORK_ACCEPTED:{order.id}", target_id=order.id,
                  actor_user_id=employer_user_id)
    return order_view(await db.work_orders.find_one({"_id": order.id}), employer_user_id)


# ---------------------------------------------------------------------------
# Delivery, approval and payment
# ---------------------------------------------------------------------------

async def submit_work(worker_user_id: str, work_order_id: str, payload,
                      ip: str | None = None) -> dict:
    order = await db.work_orders.find_one({"_id": work_order_id})
    if not order or order["worker_user_id"] != worker_user_id:
        raise work_order_not_found()
    if order.get("status") not in ("IN_PROGRESS", "REJECTED"):
        raise work_invalid_state("This work cannot be submitted right now.")
    now = utcnow_iso()
    await db.work_orders.update_one(
        {"_id": work_order_id},
        {"$set": {"status": "SUBMITTED", "submission": payload.submission.strip(),
                  "submitted_at": now, "updated_at": now}},
    )
    await db.work_listings.update_one(
        {"_id": order["listing_id"]}, {"$set": {"status": "SUBMITTED", "updated_at": now}}
    )
    await audit_service.record(
        audit_service.WORK_SUBMITTED, actor_user_id=worker_user_id,
        target_user_id=order["employer_user_id"], metadata={"work_order_id": work_order_id}, ip=ip,
    )
    await _notify(order["employer_user_id"],
                  f"Work submitted for {order.get('title')}.",
                  event_key=f"WORK_SUBMITTED:{work_order_id}:{now}", target_id=work_order_id,
                  actor_user_id=worker_user_id)
    return order_view(await db.work_orders.find_one({"_id": work_order_id}), worker_user_id)


async def approve_work(employer_user_id: str, work_order_id: str, ip: str | None = None) -> dict:
    """Releases escrow and pays the worker through the Phase 2 economy service."""
    order = await db.work_orders.find_one({"_id": work_order_id})
    if not order:
        raise work_order_not_found()
    if not await can_act_as_employer(order, employer_user_id, "APPROVE_WORK"):
        raise work_order_not_found()
    if order.get("status") != "SUBMITTED":
        raise work_invalid_state("Only submitted work can be approved.")

    reward = economy_service.parse_amount(order["reward"])
    worker_user_id = order["worker_user_id"]
    worker_alexander_id = await _alexander_id(worker_user_id)
    payer = payer_account(order)
    employer_alexander_id = order.get("employer_display") \
        or await _alexander_id(order["employer_user_id"])

    if order.get("escrow_locked"):
        await economy_service.unlock(
            payer, reward, idempotency_key=f"work:{work_order_id}:unlock",
            reference_type="WORK_ORDER", reference_id=work_order_id,
            description=f"Escrow release: {order.get('title')}",
        )
    payment = await economy_service.debit(
        payer, reward,
        transaction_type=TransactionType.WORK_PAYMENT.value,
        idempotency_key=f"work:{work_order_id}:payment",
        reference_type="WORK_ORDER", reference_id=work_order_id,
        description=f"Work payment: {order.get('title')}",
        metadata={"counterparty": worker_alexander_id}, ip=ip,
    )
    try:
        earning = await economy_service.credit(
            worker_user_id, reward,
            transaction_type=TransactionType.WORK_EARNING.value,
            idempotency_key=f"work:{work_order_id}:earning",
            reference_type="WORK_ORDER", reference_id=work_order_id,
            description=f"Work earning: {order.get('title')}",
            metadata={"counterparty": employer_alexander_id}, ip=ip,
        )
    except Exception:
        await economy_service.reverse(
            payment.id, reason=f"Work order {work_order_id} settlement failed",
            actor_user_id=employer_user_id, ip=ip,
        )
        raise

    now = utcnow_iso()
    xp = config.WORK_XP_REWARD.get(order.get("work_type", "TASK"), 120)
    await db.work_orders.update_one(
        {"_id": work_order_id},
        {"$set": {"status": "COMPLETED", "approved_at": now, "escrow_locked": False,
                  "payment_transaction_id": payment.id, "earning_transaction_id": earning.id,
                  "xp_awarded": xp, "updated_at": now}},
    )
    await db.work_listings.update_one(
        {"_id": order["listing_id"]},
        {"$set": {"status": "COMPLETED", "escrow_locked": False, "updated_at": now}},
    )
    await db.career_profiles.update_one(
        {"user_id": worker_user_id}, {"$inc": {"work_completed": 1}}, upsert=False,
    )
    await career_service.ensure_career(worker_user_id)
    await career_service.record_earning(worker_user_id, reward)

    listing = await db.work_listings.find_one({"_id": order["listing_id"]}, {"skills": 1})
    await career_service.add_xp(worker_user_id, xp,
                                skill_codes=(listing or {}).get("skills") or [],
                                reason="WORK_APPROVED")
    # Phase 7: business-backed payment is mirrored into business accounting and
    # progression. The money itself already moved through the economy above.
    if order.get("employer_business_id"):
        from . import business_service, business_treasury_service
        from ..models import BusinessFinancialType
        await business_treasury_service.record_financial(
            order["employer_business_id"],
            record_type=BusinessFinancialType.BUSINESS_WORK_PAYMENT.value, direction="OUT",
            amount=reward, transaction_id=payment.id, counterparty_user_id=worker_user_id,
            counterparty_alexander_id=worker_alexander_id, reference_type="WORK_ORDER",
            reference_id=work_order_id, description=f"Work payment: {order.get('title')}",
        )
        await business_service.on_work_completed(
            order["employer_business_id"], order, reward, worker_user_id)
    for action, actor in ((audit_service.WORK_APPROVED, employer_user_id),
                          (audit_service.WORK_PAYMENT, employer_user_id),
                          (audit_service.WORK_COMPLETED, worker_user_id)):
        await audit_service.record(
            action, actor_user_id=actor,
            metadata={"work_order_id": work_order_id, "amount": str(reward),
                      "transaction_id": payment.id}, ip=ip,
        )
    await _notify(worker_user_id,
                  f"Your work was approved. You earned {reward:,} ALEX.",
                  event_key=f"WORK_APPROVED:{work_order_id}", target_id=work_order_id,
                  actor_user_id=employer_user_id)
    await _activity(worker_user_id, "WORK_COMPLETED",
                    f"Completed digital work: {order.get('title')}",
                    {"work_order_id": work_order_id, "work_type": order.get("work_type")})
    return order_view(await db.work_orders.find_one({"_id": work_order_id}), employer_user_id)


async def reject_work(employer_user_id: str, work_order_id: str, payload,
                      ip: str | None = None) -> dict:
    order = await db.work_orders.find_one({"_id": work_order_id})
    if not order:
        raise work_order_not_found()
    if not await can_act_as_employer(order, employer_user_id, "APPROVE_WORK"):
        raise work_order_not_found()
    if order.get("status") != "SUBMITTED":
        raise work_invalid_state("Only submitted work can be rejected.")
    now = utcnow_iso()
    await db.work_orders.update_one(
        {"_id": work_order_id},
        {"$set": {"status": "REJECTED", "rejection_reason": (payload.reason or "").strip() or None,
                  "updated_at": now}},
    )
    await db.work_listings.update_one(
        {"_id": order["listing_id"]}, {"$set": {"status": "IN_PROGRESS", "updated_at": now}}
    )
    await audit_service.record(
        audit_service.WORK_REJECTED, actor_user_id=employer_user_id,
        target_user_id=order["worker_user_id"], metadata={"work_order_id": work_order_id}, ip=ip,
    )
    await _notify(order["worker_user_id"],
                  f"Revisions were requested for {order.get('title')}.",
                  event_key=f"WORK_REJECTED:{work_order_id}:{now}", target_id=work_order_id,
                  actor_user_id=employer_user_id)
    return order_view(await db.work_orders.find_one({"_id": work_order_id}), employer_user_id)


async def cancel_work(user_id: str, work_order_id: str, ip: str | None = None) -> dict:
    """Cancels an engagement and returns locked ALEX to the employer."""
    order = await db.work_orders.find_one({"_id": work_order_id})
    if not order:
        raise work_order_not_found()
    is_employer_side = await can_act_as_employer(order, user_id, "MANAGE_WORK")
    if not is_employer_side and user_id != order["worker_user_id"]:
        raise work_order_not_found()
    if order.get("status") in ("COMPLETED", "CANCELLED"):
        raise work_invalid_state("This engagement is already finished.")

    reward = economy_service.parse_amount(order["reward"])
    if order.get("escrow_locked"):
        await economy_service.unlock(
            payer_account(order), reward,
            idempotency_key=f"work:{work_order_id}:cancel-unlock",
            reference_type="WORK_ORDER", reference_id=work_order_id,
            description=f"Escrow returned: {order.get('title')}",
        )
    now = utcnow_iso()
    await db.work_orders.update_one(
        {"_id": work_order_id},
        {"$set": {"status": "CANCELLED", "cancelled_at": now, "escrow_locked": False,
                  "updated_at": now}},
    )
    await db.work_listings.update_one(
        {"_id": order["listing_id"]},
        {"$set": {"status": "CANCELLED", "escrow_locked": False, "updated_at": now}},
    )
    await career_service.ensure_career(order["worker_user_id"])
    await db.career_profiles.update_one(
        {"user_id": order["worker_user_id"]}, {"$inc": {"work_cancelled": 1}}
    )
    await audit_service.record(
        audit_service.WORK_CANCELLED, actor_user_id=user_id,
        metadata={"work_order_id": work_order_id, "returned": str(reward)}, ip=ip,
    )
    if order.get("employer_business_id"):
        from . import business_service
        if is_employer_side:
            await _notify(order["worker_user_id"], f"{order.get('title')} was cancelled.",
                          event_key=f"WORK_CANCELLED:{work_order_id}",
                          target_id=work_order_id)
        else:
            await business_service.notify_owners(
                order["employer_business_id"], f"{order.get('title')} was cancelled.",
                event_key=f"WORK_CANCELLED:{work_order_id}", actor_user_id=user_id,
            )
        await business_service.refresh_metrics(order["employer_business_id"])
    else:
        other = order["worker_user_id"] if user_id == order["employer_user_id"] \
            else order["employer_user_id"]
        await _notify(other, f"{order.get('title')} was cancelled.",
                      event_key=f"WORK_CANCELLED:{work_order_id}", target_id=work_order_id)
    return order_view(await db.work_orders.find_one({"_id": work_order_id}), user_id)


async def close_listing(employer_user_id: str, listing_id: str, ip: str | None = None) -> dict:
    listing = await db.work_listings.find_one({"_id": listing_id})
    if not listing:
        raise work_not_found()
    if not await can_act_as_employer(listing, employer_user_id, "MANAGE_WORK"):
        raise work_not_found()
    if listing.get("status") != "OPEN":
        raise work_invalid_state("Only open work can be closed.")
    now = utcnow_iso()
    await db.work_listings.update_one(
        {"_id": listing_id},
        {"$set": {"status": "CLOSED", "closed_at": now, "updated_at": now}},
    )
    await audit_service.record(
        audit_service.WORK_CANCELLED, actor_user_id=employer_user_id,
        metadata={"listing_id": listing_id, "action": "CLOSED"}, ip=ip,
    )
    return await listing_view(await db.work_listings.find_one({"_id": listing_id}),
                              employer_user_id)


# ---------------------------------------------------------------------------
# Reviews and history
# ---------------------------------------------------------------------------

async def review_work(reviewer_user_id: str, work_order_id: str, payload,
                      ip: str | None = None) -> dict:
    order = await db.work_orders.find_one({"_id": work_order_id})
    if not order or reviewer_user_id not in (order["employer_user_id"], order["worker_user_id"]):
        raise work_order_not_found()
    if order.get("status") != "COMPLETED":
        raise work_invalid_state("Only completed work can be reviewed.")
    reviewee_user_id = order["worker_user_id"] if reviewer_user_id == order["employer_user_id"] \
        else order["employer_user_id"]
    if reviewee_user_id == reviewer_user_id:
        raise forbidden("You cannot review yourself.")

    review = WorkReview(
        work_order_id=work_order_id, reviewer_user_id=reviewer_user_id,
        reviewee_user_id=reviewee_user_id, rating=int(payload.rating),
        comment=(payload.comment or "").strip()[:config.WORK_REVIEW_COMMENT_MAX_LENGTH] or None,
    )
    try:
        await db.work_reviews.insert_one(review.to_mongo())
    except DuplicateKeyError:
        raise review_exists()

    await career_service.ensure_career(reviewee_user_id)
    await db.career_profiles.update_one(
        {"user_id": reviewee_user_id},
        {"$inc": {"rating_total": review.rating, "rating_count": 1},
         "$set": {"updated_at": utcnow_iso()}},
    )
    await audit_service.record(
        audit_service.WORK_REVIEWED, actor_user_id=reviewer_user_id,
        target_user_id=reviewee_user_id,
        metadata={"work_order_id": work_order_id, "rating": review.rating}, ip=ip,
    )
    await _notify(reviewee_user_id, f"You received a {review.rating}-star review.",
                  event_key=f"WORK_REVIEW:{review.id}", target_id=work_order_id,
                  actor_user_id=reviewer_user_id)
    # A worker reviewing a business-backed engagement also rates the business.
    if order.get("employer_business_id") and reviewer_user_id == order["worker_user_id"]:
        from . import business_service
        await business_service.on_work_review(order["employer_business_id"], review.rating)
    return {"review_id": review.id, "rating": review.rating}


async def reviews_for(user_id: str, limit: int = 20) -> list[dict]:
    docs = await db.work_reviews.find({"reviewee_user_id": user_id}) \
        .sort("created_at", -1).to_list(limit)
    return [
        {"rating": d.get("rating"), "comment": d.get("comment"),
         "reviewer_alexander_id": await _alexander_id(d["reviewer_user_id"]),
         "created_at": d.get("created_at")}
        for d in docs
    ]


async def my_work(user_id: str) -> dict:
    career = await career_service.read_career(user_id)
    active = await db.work_orders.find(
        {"$or": [{"worker_user_id": user_id}, {"employer_user_id": user_id}],
         "status": {"$in": ["IN_PROGRESS", "SUBMITTED", "REJECTED"]}}
    ).sort("created_at", -1).to_list(50)
    completed = await db.work_orders.find(
        {"$or": [{"worker_user_id": user_id}, {"employer_user_id": user_id}],
         "status": "COMPLETED"}
    ).sort("approved_at", -1).to_list(50)
    applications = await db.work_applications.find({"worker_user_id": user_id}) \
        .sort("created_at", -1).to_list(50)
    created = await db.work_listings.find({"employer_user_id": user_id}) \
        .sort("created_at", -1).to_list(50)

    application_items = []
    for a in applications:
        listing = await db.work_listings.find_one(
            {"_id": a["listing_id"]}, {"title": 1, "reward": 1, "status": 1, "work_type": 1})
        application_items.append({
            "application_id": a["_id"], "listing_id": a["listing_id"],
            "title": (listing or {}).get("title"), "reward": (listing or {}).get("reward"),
            "work_type": (listing or {}).get("work_type"),
            "status": a.get("status"), "created_at": a.get("created_at"),
        })

    return {
        "active": [order_view(d, user_id) for d in active],
        "completed": [order_view(d, user_id) for d in completed],
        "applications": application_items,
        "created": [await listing_view(d, user_id) for d in created],
        "summary": {
            "active_count": len(active),
            "application_count": len([a for a in applications if a.get("status") == "APPLIED"]),
            "completed_count": career.work_completed,
            "lifetime_earnings": career.lifetime_earnings,
            "reputation": await career_service.reputation(user_id),
        },
        "reviews": await reviews_for(user_id),
        "disclaimer": config.WORK_DISCLAIMER,
    }


async def get_order(user_id: str, work_order_id: str) -> dict:
    order = await db.work_orders.find_one({"_id": work_order_id})
    if not order or user_id not in (order["employer_user_id"], order["worker_user_id"]):
        raise work_order_not_found()
    view = order_view(order, user_id)
    view["counterparty_alexander_id"] = await _alexander_id(
        order["worker_user_id"] if user_id == order["employer_user_id"]
        else order["employer_user_id"]
    )
    view["my_review"] = bool(await db.work_reviews.find_one(
        {"work_order_id": work_order_id, "reviewer_user_id": user_id}, {"_id": 1}))
    return view
