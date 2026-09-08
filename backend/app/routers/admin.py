from fastapi import APIRouter, Depends, Query, Request

from ..db import db
from ..deps import client_ip, get_admin_user
from ..errors import not_found
from ..models import AccountStatusUpdateRequest, Transaction, TransactionStatus, User, utcnow_iso
from ..services import audit_service, ledger_service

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
    async for wallet in db.wallets.find({}, {"available": 1, "locked": 1}):
        total_alex += int(wallet.get("available", "0")) + int(wallet.get("locked", "0"))
        total_locked += int(wallet.get("locked", "0"))

    return {
        "wallets_total": await db.wallets.count_documents({}),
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
