from fastapi import APIRouter, Depends, Query, Request

from ..db import db
from ..deps import client_ip, get_admin_user
from ..errors import not_found
from ..models import AccountStatusUpdateRequest, User, utcnow_iso
from ..services import audit_service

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
