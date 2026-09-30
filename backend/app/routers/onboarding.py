from fastapi import APIRouter, Depends, Request

from ..deps import client_ip, get_active_user
from ..models import AvatarUpdateRequest, PeopleProfileUpdateRequest, ProfileUpdateRequest, User
from ..services import onboarding_service

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


def _serialize(result: dict) -> dict:
    onboarding = result["onboarding"]
    payload = {
        "status": onboarding.status,
        "steps": onboarding.steps,
        "completed_at": onboarding.completed_at,
    }
    identity = result.get("identity")
    if identity:
        payload["identity"] = {
            "alexander_id": identity.alexander_id,
            "tagline": identity.tagline,
            "country": identity.country,
            "created_at": identity.created_at,
        }
    avatar = result.get("avatar")
    if avatar:
        payload["avatar"] = {"image_url": avatar.image_url, "source": avatar.source,
                             "preset_id": avatar.preset_id}
    wallet = result.get("wallet")
    if wallet:
        payload["wallet"] = {"currency": wallet.currency, "balance": wallet.balance,
                             "status": wallet.status}
    return payload


@router.get("")
async def status(user: User = Depends(get_active_user)):
    onboarding = await onboarding_service.get_onboarding(user.id)
    from ..services import identity_service
    identity = await identity_service.get_identity(user.id)
    return _serialize({"onboarding": onboarding, "identity": identity})


@router.post("/start")
async def start(request: Request, user: User = Depends(get_active_user)):
    return _serialize(await onboarding_service.start(user.id, ip=client_ip(request)))


@router.post("/profile")
async def profile(payload: ProfileUpdateRequest, request: Request,
                  user: User = Depends(get_active_user)):
    identity = await onboarding_service.save_profile(
        user.id, payload.tagline, payload.country, ip=client_ip(request)
    )
    onboarding = await onboarding_service.get_onboarding(user.id)
    return _serialize({"onboarding": onboarding, "identity": identity})


@router.post("/avatar")
async def avatar(payload: AvatarUpdateRequest, request: Request,
                 user: User = Depends(get_active_user)):
    avatar_doc = await onboarding_service.save_avatar(
        user.id, preset_id=payload.preset_id, media_path=payload.media_path,
        ip=client_ip(request),
    )
    onboarding = await onboarding_service.get_onboarding(user.id)
    from ..services import identity_service
    return _serialize({
        "onboarding": onboarding,
        "identity": await identity_service.get_identity(user.id),
        "avatar": avatar_doc,
    })


@router.post("/complete")
async def complete(request: Request, user: User = Depends(get_active_user)):
    return _serialize(await onboarding_service.complete(user.id, ip=client_ip(request)))


@router.post("/people")
async def people(payload: PeopleProfileUpdateRequest, request: Request,
                 user: User = Depends(get_active_user)):
    """Steps 2–5 of the people-first onboarding (about, intent, interests, intro)."""
    return await onboarding_service.save_people(user.id, payload, ip=client_ip(request))
