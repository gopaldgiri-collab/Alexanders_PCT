"""Read models — decides what is public vs private."""
from ..db import db
from ..models import User, UserSettings
from pymongo.errors import DuplicateKeyError
from . import avatar_service, identity_service, wallet_service


async def get_settings(user_id: str) -> UserSettings:
    doc = await db.settings.find_one({"user_id": user_id})
    if doc:
        return UserSettings.from_mongo(doc)
    settings = UserSettings(user_id=user_id)
    try:
        await db.settings.insert_one(settings.to_mongo())
    except DuplicateKeyError:
        settings = UserSettings.from_mongo(await db.settings.find_one({"user_id": user_id}))
    return settings


def account_view(user: User) -> dict:
    """Private account view for the authenticated owner only."""
    return {
        "email": user.email,
        "email_verified": user.email_verified,
        "role": user.role,
        "status": user.status,
        "onboarding_status": user.onboarding_status,
        "auth_providers": user.auth_providers,
        "created_at": user.created_at,
        "last_login_at": user.last_login_at,
    }


async def session_view(user: User) -> dict:
    identity = await identity_service.get_identity(user.id)
    avatar = await avatar_service.get_avatar(user.id)
    wallet = await wallet_service.get_wallet(user.id)
    return {
        "account": account_view(user),
        "identity": {
            "alexander_id": identity.alexander_id,
            "tagline": identity.tagline,
            "country": identity.country,
            "reputation": identity.reputation,
            "created_at": identity.created_at,
        } if identity else None,
        "avatar": {
            "image_url": avatar.image_url,
            "source": avatar.source,
            "preset_id": avatar.preset_id,
        } if avatar else None,
        "wallet": {
            "wallet_id": wallet.id,
            "currency": wallet.currency,
            "available": wallet.available,
            "locked": wallet.locked,
            "total": wallet.total,
            "balance": wallet.total,
            "status": wallet.status,
        } if wallet else None,
    }


async def public_profile_view(alexander_id: str) -> dict | None:
    identity = await identity_service.get_by_alexander_id(alexander_id)
    if not identity:
        return None
    settings = await get_settings(identity.user_id)
    if not settings.profile_public:
        return None
    # Phase 5: a citizen who chose a PRIVATE profile stays private everywhere.
    if settings.profile_visibility == "PRIVATE":
        return None
    avatar = await avatar_service.get_avatar(identity.user_id)
    view = {
        "alexander_id": identity.alexander_id,
        "tagline": identity.tagline,
        "country": identity.country,
        "reputation": identity.reputation,
        "achievements": identity.achievements,
        "avatar_url": avatar.image_url if avatar else None,
    }
    if settings.show_join_date:
        view["created_at"] = identity.created_at
    if settings.show_balance_publicly:
        wallet = await wallet_service.get_wallet(identity.user_id)
        view["balance"] = wallet.total if wallet else None
        view["currency"] = wallet.currency if wallet else None
    return view
