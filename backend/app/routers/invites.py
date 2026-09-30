"""Personal invite links (authenticated side)."""
from fastapi import APIRouter, Depends

from ..deps import get_active_user, get_admin_user
from ..models import InviteClaimRequest, User
from ..services import invite_service

router = APIRouter(prefix="/invites", tags=["invites"])


@router.get("/me")
async def my_invite(user: User = Depends(get_active_user)):
    """Your personal invite link + aggregate counts (never who joined)."""
    return await invite_service.my_invite(user.id)


@router.post("/claim")
async def claim_invite(payload: InviteClaimRequest, user: User = Depends(get_active_user)):
    """Called once after sign-up (password or Google) when the visitor arrived via /join/<code>."""
    return await invite_service.claim(user.id, payload.code)


@router.get("/admin/summary")
async def invite_summary(_: User = Depends(get_admin_user)):
    return await invite_service.admin_summary()
