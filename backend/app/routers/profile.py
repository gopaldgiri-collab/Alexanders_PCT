from fastapi import APIRouter, Depends, Request

from ..db import db
from ..deps import client_ip, get_active_user, get_onboarded_user
from ..errors import not_found
from ..models import ProfileUpdateRequest, SettingsUpdateRequest, User, utcnow_iso
from ..services import audit_service, identity_service, user_service

router = APIRouter(tags=["profile"])


@router.get("/profile/me")
async def my_profile(user: User = Depends(get_active_user)):
    settings = await user_service.get_settings(user.id)
    return {
        **await user_service.session_view(user),
        "settings": settings.model_dump(exclude={"id", "user_id"}),
    }


@router.patch("/profile/me")
async def update_profile(payload: ProfileUpdateRequest, request: Request,
                         user: User = Depends(get_active_user)):
    updates = {"updated_at": utcnow_iso()}
    if payload.tagline is not None:
        updates["tagline"] = payload.tagline.strip()
    if payload.country is not None:
        updates["country"] = payload.country.strip()
    await identity_service.ensure_identity(user.id)
    await db.alexander_identities.update_one({"user_id": user.id}, {"$set": updates})
    await audit_service.record(audit_service.PROFILE_UPDATED, actor_user_id=user.id,
                               ip=client_ip(request))
    return await user_service.session_view(user)


@router.get("/profile/{alexander_id}")
async def public_profile(alexander_id: str):
    view = await user_service.public_profile_view(alexander_id)
    if not view:
        raise not_found("PROFILE_NOT_FOUND", "This Alexander profile is not available.")
    return view


@router.get("/settings")
async def get_settings(user: User = Depends(get_active_user)):
    settings = await user_service.get_settings(user.id)
    return {
        "account": user_service.account_view(user),
        "privacy": settings.model_dump(exclude={"id", "user_id", "created_at", "updated_at"}),
    }


@router.put("/settings")
async def update_settings(payload: SettingsUpdateRequest, request: Request,
                          user: User = Depends(get_active_user)):
    await user_service.get_settings(user.id)
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updates["updated_at"] = utcnow_iso()
    await db.settings.update_one({"user_id": user.id}, {"$set": updates})
    await audit_service.record(audit_service.SETTINGS_UPDATED, actor_user_id=user.id,
                               metadata=updates, ip=client_ip(request))
    settings = await user_service.get_settings(user.id)
    return settings.model_dump(exclude={"id", "user_id", "created_at", "updated_at"})


@router.get("/wallet")
async def get_wallet(user: User = Depends(get_onboarded_user)):
    """Read-only. There is no client-controlled balance modification in Phase 1."""
    from ..services import wallet_service
    wallet = await wallet_service.get_wallet(user.id)
    if not wallet:
        raise not_found("WALLET_NOT_FOUND", "Wallet not found.")
    return {
        "currency": wallet.currency,
        "balance": wallet.balance,
        "status": wallet.status,
        "initialized_at": wallet.initialized_at,
        "read_only": True,
    }
