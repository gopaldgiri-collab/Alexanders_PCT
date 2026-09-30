"""Personal invite links (authenticated side)."""
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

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


class SharedRequest(BaseModel):
    channel: str = Field(default="share", max_length=16)


@router.post("/shared")
async def invite_shared(payload: SharedRequest, user: User = Depends(get_active_user)):
    """Top of the funnel: the member tapped Share / WhatsApp / Copy for their invite."""
    return {"ok": await invite_service.record_shared(user.id, payload.channel)}


@router.get("/welcome")
async def invite_welcome(user: User = Depends(get_active_user)):
    return await invite_service.welcome(user.id)


@router.post("/welcome/dismiss")
async def invite_welcome_dismiss(user: User = Depends(get_active_user)):
    return await invite_service.dismiss_welcome(user.id)


@router.get("/admin/insights")
async def invite_insights(days: int = Query(30, ge=7, le=90), _: User = Depends(get_admin_user)):
    return await invite_service.insights(days)


@router.get("/admin/summary")
async def invite_summary(_: User = Depends(get_admin_user)):
    return await invite_service.admin_summary()
