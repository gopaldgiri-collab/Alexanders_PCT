from fastapi import APIRouter, Depends, Query, Request

from .. import config
from ..db import db
from ..deps import client_ip, get_admin_user
from ..errors import not_found
from ..models import (
    AccountStatusUpdateRequest, BusinessStatusRequest, ReportStatusUpdateRequest, Transaction,
    TransactionStatus, User, utcnow_iso,
)
from ..services import audit_service, ledger_service, report_service, social_service

router = APIRouter(prefix="/admin", tags=["admin"])


async def _summary(doc: dict) -> dict:
    user_id = doc["_id"]
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    wallet = await db.wallets.find_one({"user_id": user_id}, {"status": 1, "initialized_at": 1})
    return {
        "user_id": user_id,
        "email": doc.get("email"),
        "alexander_id": identity.get("alexander_id") if identity else None,
        "status": doc.get("status"),
        "role": doc.get("role"),
        "onboarding_status": doc.get("onboarding_status"),
        "created_at": doc.get("created_at"),
        "last_login_at": doc.get("last_login_at"),
        "wallet_exists": wallet is not None,
        "wallet_status": wallet.get("status") if wallet else None,
    }


@router.get("/users")
async def list_users(limit: int = Query(50, le=200), _: User = Depends(get_admin_user)):
    docs = await db.users.find({}).sort("created_at", -1).to_list(limit)
    return {"users": [await _summary(d) for d in docs]}


@router.get("/users/{user_id}")
async def get_user(user_id: str, _: User = Depends(get_admin_user)):
    doc = await db.users.find_one({"_id": user_id})
    if not doc:
        raise not_found()
    return await _summary(doc)


@router.patch("/users/{user_id}/status")
async def set_status(user_id: str, payload: AccountStatusUpdateRequest, request: Request,
                     admin: User = Depends(get_admin_user)):
    doc = await db.users.find_one({"_id": user_id})
    if not doc:
        raise not_found()
    now = utcnow_iso()
    await db.users.update_one(
        {"_id": user_id}, {"$set": {"status": payload.status.value, "updated_at": now},
                           "$inc": {"token_version": 1}}
    )
    if payload.status.value != "ACTIVE":
        await db.sessions.delete_many({"user_id": user_id})
    await audit_service.record(
        audit_service.ACCOUNT_STATUS_CHANGED, actor_user_id=admin.id, target_user_id=user_id,
        metadata={"from": doc.get("status"), "to": payload.status.value}, ip=client_ip(request),
    )
    return await _summary(await db.users.find_one({"_id": user_id}))


@router.get("/audit")
async def audit(limit: int = Query(100, le=500), _: User = Depends(get_admin_user)):
    docs = await db.audit_logs.find({}, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return {"entries": docs}


# ---------------------------------------------------------------------------
# Phase 2 — economy monitoring only.
# There are deliberately NO endpoints to add, remove, set or edit any balance.
# ---------------------------------------------------------------------------

@router.get("/economy/overview")
async def economy_overview(_: User = Depends(get_admin_user)):
    total_alex = 0
    total_locked = 0
    citizen_alex = 0
    business_alex = 0
    async for wallet in db.wallets.find({}, {"available": 1, "locked": 1, "account_type": 1}):
        total = int(wallet.get("available", "0")) + int(wallet.get("locked", "0"))
        total_alex += total
        total_locked += int(wallet.get("locked", "0"))
        # Phase 7: business treasuries are reported separately so the citizen
        # money supply stays meaningful.
        if wallet.get("account_type") == "BUSINESS":
            business_alex += total
        else:
            citizen_alex += total

    return {
        "wallets_total": await db.wallets.count_documents({}),
        "citizen_wallets": await db.wallets.count_documents(
            {"account_type": {"$ne": "BUSINESS"}}),
        "business_treasuries": await db.wallets.count_documents({"account_type": "BUSINESS"}),
        "total_alex_citizens": str(citizen_alex),
        "total_alex_businesses": str(business_alex),
        "wallets_frozen": await db.wallets.count_documents({"status": "FROZEN"}),
        "wallets_closed": await db.wallets.count_documents({"status": "CLOSED"}),
        "total_alex_recorded": str(total_alex),
        "total_alex_locked": str(total_locked),
        "transactions_total": await db.transactions.count_documents({}),
        "transactions_completed": await db.transactions.count_documents(
            {"status": TransactionStatus.COMPLETED.value}),
        "transactions_pending": await db.transactions.count_documents(
            {"status": TransactionStatus.PENDING.value}),
        "transactions_failed": await db.transactions.count_documents(
            {"status": TransactionStatus.FAILED.value}),
        "ledger_entries": await db.ledger_entries.count_documents({}),
    }


@router.get("/economy/transactions")
async def economy_transactions(status: str | None = Query(None), limit: int = Query(50, le=200),
                               _: User = Depends(get_admin_user)):
    query = {"status": status.upper()} if status else {}
    docs = await db.transactions.find(query).sort("created_at", -1).to_list(limit)
    return {"transactions": [
        {
            "transaction_id": d["_id"],
            "amount": d["amount"],
            "currency": d["currency"],
            "transaction_type": d["transaction_type"],
            "status": d["status"],
            "sender_alexander_id": d.get("sender_alexander_id"),
            "receiver_alexander_id": d.get("receiver_alexander_id"),
            "reference_type": d.get("reference_type"),
            "created_at": d.get("created_at"),
            "completed_at": d.get("completed_at"),
            "failure_reason": d.get("failure_reason"),
        } for d in docs
    ]}


@router.get("/economy/wallets")
async def economy_wallets(status: str | None = Query(None), limit: int = Query(50, le=200),
                          _: User = Depends(get_admin_user)):
    query = {"status": status.upper()} if status else {}
    docs = await db.wallets.find(query).sort("created_at", -1).to_list(limit)
    out = []
    for d in docs:
        identity = await db.alexander_identities.find_one({"user_id": d["user_id"]}, {"alexander_id": 1})
        out.append({
            "wallet_id": d["_id"],
            "alexander_id": identity.get("alexander_id") if identity else None,
            "currency": d.get("currency"),
            "available": d.get("available", "0"),
            "locked": d.get("locked", "0"),
            "total": str(int(d.get("available", "0")) + int(d.get("locked", "0"))),
            "status": d.get("status"),
            "initialized_at": d.get("initialized_at"),
        })
    return {"wallets": out}


@router.get("/economy/reconciliation")
async def economy_reconciliation(limit: int = Query(500, le=2000), _: User = Depends(get_admin_user)):
    """Internal integrity check — wallet totals versus net ledger activity."""
    return await ledger_service.reconcile(limit=limit)


# ---------------------------------------------------------------------------
# Phase 3 — asset / marketplace monitoring only.
# No ownership editing, no balance editing, no economic bypasses.
# ---------------------------------------------------------------------------

@router.get("/marketplace/overview")
async def marketplace_overview(_: User = Depends(get_admin_user)):
    return {
        "assets_total": await db.assets.count_documents({}),
        "assets_listed": await db.assets.count_documents({"status": "LISTED"}),
        "assets_owned": await db.assets.count_documents({"owner_user_id": {"$ne": None}}),
        "assets_locked": await db.assets.count_documents({"status": "LOCKED"}),
        "assets_suspended": await db.assets.count_documents({"status": "SUSPENDED"}),
        "listings_active": await db.listings.count_documents({"status": "ACTIVE"}),
        "listings_sold": await db.listings.count_documents({"status": "SOLD"}),
        "orders_total": await db.orders.count_documents({}),
        "orders_completed": await db.orders.count_documents({"status": "COMPLETED"}),
        "orders_failed": await db.orders.count_documents({"status": "FAILED"}),
        "ownership_records": await db.ownerships.count_documents({}),
    }


@router.get("/marketplace/listings")
async def marketplace_listings(status: str | None = Query(None), limit: int = Query(50, le=200),
                               _: User = Depends(get_admin_user)):
    query = {"status": status.upper()} if status else {}
    docs = await db.listings.find(query).sort("created_at", -1).to_list(limit)
    return {"listings": [
        {
            "listing_id": d["_id"], "asset_code": d.get("asset_code"), "price": d.get("price"),
            "minimum_price": d.get("minimum_price"), "status": d.get("status"),
            "seller_alexander_id": d.get("seller_alexander_id"),
            "created_at": d.get("created_at"),
        } for d in docs
    ]}


@router.get("/marketplace/orders")
async def marketplace_orders(status: str | None = Query(None), limit: int = Query(50, le=200),
                             _: User = Depends(get_admin_user)):
    query = {"status": status.upper()} if status else {}
    docs = await db.orders.find(query).sort("created_at", -1).to_list(limit)
    return {"orders": [
        {
            "order_id": d["_id"], "asset_code": d.get("asset_code"), "price": d.get("price"),
            "status": d.get("status"), "buyer_alexander_id": d.get("buyer_alexander_id"),
            "seller_alexander_id": d.get("seller_alexander_id"),
            "purchase_transaction_id": d.get("purchase_transaction_id"),
            "sale_transaction_id": d.get("sale_transaction_id"),
            "created_at": d.get("created_at"), "completed_at": d.get("completed_at"),
            "failure_reason": d.get("failure_reason"),
        } for d in docs
    ]}


@router.get("/assets")
async def admin_assets(status: str | None = Query(None), limit: int = Query(50, le=200),
                       _: User = Depends(get_admin_user)):
    query = {"status": status.upper()} if status else {}
    docs = await db.assets.find(query).sort("created_at", -1).to_list(limit)
    out = []
    for d in docs:
        identity = None
        if d.get("owner_user_id"):
            identity = await db.alexander_identities.find_one(
                {"user_id": d["owner_user_id"]}, {"alexander_id": 1}
            )
        out.append({
            "asset_id": d["_id"], "asset_code": d.get("asset_code"), "name": d.get("name"),
            "category": d.get("category"), "asset_type": d.get("asset_type"),
            "status": d.get("status"), "visibility": d.get("visibility"),
            "owner_alexander_id": identity.get("alexander_id") if identity else None,
            "current_value": d.get("current_value"),
            "acquisition_price": d.get("acquisition_price"),
            "minimum_resale_price": d.get("minimum_resale_price"),
            "transfer_count": d.get("transfer_count", 0),
        })
    return {"assets": out}


# ---------------------------------------------------------------------------
# Phase 4 — world monitoring only. No ownership, balance or geography mutation
# is exposed here; world creation remains a controlled server-side operation.
# ---------------------------------------------------------------------------

@router.get("/world/overview")
async def world_overview(_: User = Depends(get_admin_user)):
    return {
        "countries": await db.countries.count_documents({}),
        "cities": await db.cities.count_documents({}),
        "cities_active": await db.cities.count_documents({"status": "ACTIVE"}),
        "districts": await db.districts.count_documents({}),
        "places": await db.places.count_documents({}),
        "buildings": await db.buildings.count_documents({}),
        "assets_placed": await db.assets.count_documents({"location.city_id": {"$ne": None}}),
        "citizens_located": await db.citizen_world.count_documents({}),
        "homes_assigned": await db.citizen_world.count_documents({"home_asset_id": {"$ne": None}}),
        "travels_total": await db.travels.count_documents({}),
        "travels_arrived": await db.travels.count_documents({"status": "ARRIVED"}),
        "visits_total": await db.visits.count_documents({}),
    }


@router.get("/world/cities")
async def world_cities(limit: int = Query(50, le=200), _: User = Depends(get_admin_user)):
    docs = await db.cities.find({}).sort("name", 1).to_list(limit)
    out = []
    for d in docs:
        country = await db.countries.find_one({"_id": d["country_id"]}, {"name": 1})
        out.append({
            "city_id": d["_id"], "code": d.get("code"), "name": d.get("name"),
            "country": country.get("name") if country else None,
            "status": d.get("status"), "timezone": d.get("timezone"),
            "assets": await db.assets.count_documents({"location.city_id": d["_id"]}),
            "listings_active": await db.assets.count_documents(
                {"location.city_id": d["_id"], "status": "LISTED"}),
            "citizens": await db.citizen_world.count_documents({"current_city_id": d["_id"]}),
        })
    return {"cities": out}


@router.get("/world/travel")
async def world_travel(limit: int = Query(50, le=200), _: User = Depends(get_admin_user)):
    docs = await db.travels.find({}).sort("created_at", -1).to_list(limit)
    return {"travels": [
        {"travel_id": d["_id"], "origin": d.get("origin_city_name"),
         "destination": d.get("destination_city_name"), "status": d.get("status"),
         "departed_at": d.get("departed_at"), "arrived_at": d.get("arrived_at")}
        for d in docs
    ]}


# ---------------------------------------------------------------------------
# Phase 5 — social monitoring and the moderation foundation.
#
# Volumes and reports only. There is deliberately NO endpoint that returns
# private message content, and social moderation can never touch wallets,
# ALEX, ownership or marketplace settlement.
# ---------------------------------------------------------------------------

@router.get("/social/overview")
async def social_overview(_: User = Depends(get_admin_user)):
    overview = {
        "citizens_total": await db.alexander_identities.count_documents({}),
        "citizens_active": await db.users.count_documents(
            {"status": "ACTIVE", "onboarding_status": "COMPLETED"}),
        "citizen_profiles": await db.citizen_profiles.count_documents({}),
        "profiles_private": await db.settings.count_documents({"profile_visibility": "PRIVATE"}),
        "profiles_limited": await db.settings.count_documents({"profile_visibility": "LIMITED"}),
        "follows_active": await db.relationships.count_documents(
            {"kind": "FOLLOW", "status": "ACTIVE"}),
        "connections_accepted": await db.relationships.count_documents(
            {"kind": "CONNECTION", "status": "ACCEPTED"}),
        "connections_pending": await db.relationships.count_documents(
            {"kind": "CONNECTION", "status": "PENDING"}),
        "blocks_active": await db.relationships.count_documents(
            {"kind": "BLOCK", "status": "ACTIVE"}),
        "conversations_total": await db.conversations.count_documents({}),
        "conversations_restricted": await db.conversations.count_documents(
            {"status": "RESTRICTED"}),
        # Volume only — message content is never exposed here.
        "messages_total": await db.messages.count_documents({}),
        "messages_deleted": await db.messages.count_documents({"status": "DELETED"}),
        "notifications_total": await db.notifications.count_documents({}),
        "notifications_unread": await db.notifications.count_documents({"read": False}),
        "activity_events": await db.activity_events.count_documents({}),
        "badges_awarded": await db.citizen_badges.count_documents({}),
    }
    overview.update(await report_service.overview())
    return overview


@router.get("/social/citizens")
async def social_citizens(limit: int = Query(50, le=200), _: User = Depends(get_admin_user)):
    docs = await db.alexander_identities.find({}).sort("created_at", -1).to_list(limit)
    out = []
    for d in docs:
        user_id = d["user_id"]
        settings = await db.settings.find_one(
            {"user_id": user_id}, {"profile_visibility": 1, "profile_public": 1, "discoverable": 1}
        ) or {}
        profile = await db.citizen_profiles.find_one(
            {"user_id": user_id}, {"digital_title": 1, "last_seen_at": 1}
        ) or {}
        out.append({
            "alexander_id": d.get("alexander_id"),
            "digital_title": profile.get("digital_title"),
            "last_seen_at": profile.get("last_seen_at"),
            "profile_visibility": "PRIVATE" if settings.get("profile_public") is False
            else settings.get("profile_visibility", "PUBLIC"),
            "discoverable": settings.get("discoverable", True),
            "followers": await db.relationships.count_documents(
                {"kind": "FOLLOW", "target_user_id": user_id, "status": "ACTIVE"}),
            "connections": await db.relationships.count_documents(
                {"kind": "CONNECTION", "status": "ACCEPTED",
                 "$or": [{"actor_user_id": user_id}, {"target_user_id": user_id}]}),
            "reports_against": await db.reports.count_documents({"reported_user_id": user_id}),
            "created_at": d.get("created_at"),
        })
    return {"citizens": out}


@router.get("/social/relationships")
async def social_relationships(kind: str | None = Query(None), status: str | None = Query(None),
                               limit: int = Query(50, le=200),
                               _: User = Depends(get_admin_user)):
    query: dict = {}
    if kind:
        query["kind"] = kind.upper()
    if status:
        query["status"] = status.upper()
    docs = await db.relationships.find(query).sort("created_at", -1).to_list(limit)
    out = []
    for d in docs:
        out.append({
            "relationship_id": d["_id"],
            "kind": d.get("kind"),
            "status": d.get("status"),
            "actor_alexander_id": await social_service.alexander_id_of(d["actor_user_id"]),
            "target_alexander_id": await social_service.alexander_id_of(d["target_user_id"]),
            "created_at": d.get("created_at"),
            "responded_at": d.get("responded_at"),
        })
    return {"relationships": out}


@router.get("/work/overview")
async def work_overview(_: User = Depends(get_admin_user)):
    """Monitoring only. Admins cannot complete work, mint ALEX or change reputation."""
    skill_rows = [
        row async for row in db.citizen_skills.aggregate([
            {"$group": {"_id": "$category", "citizens": {"$sum": 1},
                        "avg_level": {"$avg": "$level"}}},
            {"$sort": {"citizens": -1}},
        ])
    ]
    return {
        "listings_total": await db.work_listings.count_documents({}),
        "listings_open": await db.work_listings.count_documents({"status": "OPEN"}),
        "listings_in_progress": await db.work_listings.count_documents({"status": "IN_PROGRESS"}),
        "listings_completed": await db.work_listings.count_documents({"status": "COMPLETED"}),
        "listings_cancelled": await db.work_listings.count_documents({"status": "CANCELLED"}),
        "applications_total": await db.work_applications.count_documents({}),
        "orders_active": await db.work_orders.count_documents(
            {"status": {"$in": ["IN_PROGRESS", "SUBMITTED", "REJECTED"]}}),
        "orders_completed": await db.work_orders.count_documents({"status": "COMPLETED"}),
        "orders_cancelled": await db.work_orders.count_documents({"status": "CANCELLED"}),
        "work_payments": await db.transactions.count_documents(
            {"transaction_type": "WORK_PAYMENT", "status": "COMPLETED"}),
        "reviews_total": await db.work_reviews.count_documents({}),
        "products_total": await db.digital_products.count_documents({}),
        "products_published": await db.digital_products.count_documents({"status": "PUBLISHED"}),
        "product_sales": await db.digital_product_orders.count_documents({"status": "COMPLETED"}),
        "challenge_claims": await db.challenge_completions.count_documents({}),
        "achievements_unlocked": await db.citizen_achievements.count_documents({}),
        "careers": await db.career_profiles.count_documents({}),
        "skill_distribution": [
            {"category": r["_id"], "citizens": r["citizens"],
             "average_level": round(r.get("avg_level") or 0, 2)}
            for r in skill_rows
        ],
    }


@router.get("/work/listings")
async def admin_work_listings(status: str | None = Query(None), limit: int = Query(50, le=200),
                              _: User = Depends(get_admin_user)):
    query = {"status": status.upper()} if status else {}
    docs = await db.work_listings.find(query).sort("created_at", -1).to_list(limit)
    return {"listings": [
        {"listing_id": d["_id"], "title": d.get("title"), "work_type": d.get("work_type"),
         "reward": d.get("reward"), "status": d.get("status"),
         "employer_alexander_id": d.get("employer_alexander_id"),
         "applications": d.get("application_count", 0), "created_at": d.get("created_at")}
        for d in docs
    ]}


@router.get("/social/reports")
async def social_reports(status: str | None = Query(None), page: int = Query(1, ge=1),
                         page_size: int = Query(25, le=100),
                         _: User = Depends(get_admin_user)):
    return await report_service.admin_list(status=status, page=page, page_size=page_size)


@router.patch("/social/reports/{report_id}")
async def update_social_report(report_id: str, payload: ReportStatusUpdateRequest,
                               request: Request, admin: User = Depends(get_admin_user)):
    """Moderation status only — no wallet, ownership or marketplace side-effects."""
    return await report_service.admin_update(report_id, payload, admin.id, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Phase 7 — business monitoring and moderation (read-mostly)
#
# Admins can observe and suspend/reinstate a business. They cannot create or
# destroy ALEX, edit a treasury balance, move ownership, force payroll, alter
# reputation or read private message content.
# ---------------------------------------------------------------------------

@router.get("/business/overview")
async def business_overview(_: User = Depends(get_admin_user)):
    treasury_total = 0
    async for wallet in db.wallets.find({"account_type": "BUSINESS"},
                                        {"available": 1, "locked": 1}):
        treasury_total += int(wallet.get("available", "0")) + int(wallet.get("locked", "0"))
    by_status = {}
    for status in config.BUSINESS_STATUSES:
        by_status[status] = await db.businesses.count_documents({"status": status})
    by_category = {}
    for category in config.BUSINESS_CATEGORIES:
        count = await db.businesses.count_documents({"category": category})
        if count:
            by_category[category] = count
    payroll_paid = 0
    async for run in db.business_payroll_runs.find({}, {"paid_amount": 1}):
        payroll_paid += int(run.get("paid_amount", "0") or 0)
    return {
        "businesses_total": await db.businesses.count_documents({}),
        "by_status": by_status,
        "by_category": by_category,
        "members_active": await db.business_members.count_documents({"status": "ACTIVE"}),
        "treasury_total": str(treasury_total),
        "business_work_listings": await db.work_listings.count_documents(
            {"employer_business_id": {"$ne": None}}),
        "business_products": await db.digital_products.count_documents(
            {"business_id": {"$ne": None}}),
        "payroll_runs": await db.business_payroll_runs.count_documents({}),
        "payroll_paid_total": str(payroll_paid),
        "ownership_transfers": await db.business_transfers.count_documents({}),
        "open_reports": await db.reports.count_documents(
            {"target_type": "BUSINESS", "status": {"$in": ["OPEN", "UNDER_REVIEW"]}}),
    }


@router.get("/business/list")
async def business_list(status: str | None = Query(None), category: str | None = Query(None),
                        q: str | None = Query(None, max_length=60),
                        limit: int = Query(50, le=200),
                        _: User = Depends(get_admin_user)):
    query: dict = {}
    if status:
        query["status"] = status.upper()
    if category:
        query["category"] = category.upper()
    if q:
        query["$or"] = [{"name": {"$regex": q.strip(), "$options": "i"}},
                        {"business_code": {"$regex": q.strip(), "$options": "i"}}]
    docs = await db.businesses.find(query).sort("created_at", -1).to_list(limit)
    items = []
    for doc in docs:
        wallet = await db.wallets.find_one({"user_id": doc["_id"]},
                                          {"available": 1, "locked": 1}) or {}
        items.append({
            "business_id": doc["_id"],
            "business_code": doc.get("business_code"),
            "name": doc.get("name"),
            "category": doc.get("category"),
            "status": doc.get("status"),
            "visibility": doc.get("visibility"),
            "founder_alexander_id": doc.get("founder_alexander_id"),
            "city": (doc.get("headquarters") or {}).get("city_name"),
            "level": doc.get("level"),
            "reputation": doc.get("reputation_score"),
            "employees": doc.get("employee_count"),
            "capital_contributed": doc.get("capital_contributed"),
            "revenue_total": doc.get("revenue_total"),
            "treasury_available": wallet.get("available", "0"),
            "treasury_locked": wallet.get("locked", "0"),
            "report_count": await db.reports.count_documents(
                {"target_type": "BUSINESS", "target_id": doc["_id"]}),
            "created_at": doc.get("created_at"),
            "launched_at": doc.get("launched_at"),
        })
    return {"items": items, "count": len(items)}


@router.get("/business/payroll")
async def business_payroll(limit: int = Query(50, le=200),
                           _: User = Depends(get_admin_user)):
    docs = await db.business_payroll_runs.find({}).sort("created_at", -1).to_list(limit)
    items = []
    for doc in docs:
        business = await db.businesses.find_one({"_id": doc["business_id"]},
                                               {"name": 1, "business_code": 1}) or {}
        items.append({
            "run_id": doc["_id"], "business_name": business.get("name"),
            "business_code": business.get("business_code"), "status": doc.get("status"),
            "member_count": doc.get("member_count"), "paid_count": doc.get("paid_count"),
            "total_amount": doc.get("total_amount"), "paid_amount": doc.get("paid_amount"),
            "created_at": doc.get("created_at"),
        })
    return {"items": items}


@router.get("/business/{business_id}")
async def business_detail(business_id: str, _: User = Depends(get_admin_user)):
    doc = await db.businesses.find_one({"_id": business_id})
    if not doc:
        raise not_found("BUSINESS_NOT_FOUND", "This business does not exist.")
    members = await db.business_members.find({"business_id": business_id}).to_list(250)
    ownership = await db.business_ownership.find({"business_id": business_id}).to_list(200)
    events = await db.business_events.find({"business_id": business_id}) \
        .sort("created_at", -1).to_list(50)
    records = await db.business_financial_records.find({"business_id": business_id}) \
        .sort("created_at", -1).to_list(50)
    wallet = await db.wallets.find_one({"user_id": business_id}) or {}
    return {
        "business": {
            "business_id": doc["_id"], "business_code": doc.get("business_code"),
            "name": doc.get("name"), "category": doc.get("category"),
            "status": doc.get("status"), "visibility": doc.get("visibility"),
            "founder_alexander_id": doc.get("founder_alexander_id"),
            "headquarters": doc.get("headquarters"),
            "level": doc.get("level"), "xp": doc.get("xp"),
            "reputation": doc.get("reputation_score"),
            "estimated_value": doc.get("estimated_value"),
            "capital_contributed": doc.get("capital_contributed"),
            "revenue_total": doc.get("revenue_total"),
            "expense_total": doc.get("expense_total"),
            "payroll_total": doc.get("payroll_total"),
            "status_reason": doc.get("status_reason"),
            "created_at": doc.get("created_at"), "closed_at": doc.get("closed_at"),
        },
        "treasury": {"available": wallet.get("available", "0"),
                     "locked": wallet.get("locked", "0"),
                     "status": wallet.get("status")},
        "members": [
            {"member_id": m["_id"], "alexander_id": m.get("alexander_id"),
             "role": m.get("role"), "status": m.get("status"),
             "joined_at": m.get("joined_at")}
            for m in members
        ],
        "ownership": [
            {"holder_alexander_id": o.get("holder_alexander_id"), "units": o.get("units"),
             "role": o.get("role"), "status": o.get("status")}
            for o in ownership
        ],
        "events": [
            {"event_type": e.get("event_type"), "message": e.get("message"),
             "created_at": e.get("created_at")}
            for e in events
        ],
        "financial_records": [
            {"record_type": r.get("record_type"), "direction": r.get("direction"),
             "amount": r.get("amount"), "transaction_id": r.get("transaction_id"),
             "created_at": r.get("created_at")}
            for r in records
        ],
    }


@router.patch("/business/{business_id}/status")
async def business_status(business_id: str, payload: BusinessStatusRequest, request: Request,
                          admin: User = Depends(get_admin_user)):
    """Moderation only: suspend or reinstate. No financial or ownership powers."""
    status = (payload.status or "").upper()
    if status not in ("SUSPENDED", "ACTIVE"):
        raise not_found("INVALID_STATUS", "Moderation can only suspend or reinstate.")
    from ..services import business_service
    return await business_service.set_status(
        business_id, admin.id, status, reason=payload.reason, admin=True,
        ip=client_ip(request),
    )
