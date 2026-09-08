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
