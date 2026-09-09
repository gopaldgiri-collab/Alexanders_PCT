from pymongo.errors import DuplicateKeyError

from ..db import db
from ..models import Onboarding, OnboardingStatus, utcnow_iso
from . import audit_service, avatar_service, identity_service, wallet_service


async def get_onboarding(user_id: str) -> Onboarding:
    doc = await db.onboarding.find_one({"user_id": user_id})
    if doc:
        return Onboarding.from_mongo(doc)
    record = Onboarding(user_id=user_id)
    try:
        await db.onboarding.insert_one(record.to_mongo())
    except DuplicateKeyError:
        record = Onboarding.from_mongo(await db.onboarding.find_one({"user_id": user_id}))
    return record


async def _mark(user_id: str, updates: dict):
    updates["updated_at"] = utcnow_iso()
    await db.onboarding.update_one({"user_id": user_id}, {"$set": updates})


async def start(user_id: str, ip: str | None = None) -> dict:
    onboarding = await get_onboarding(user_id)
    identity = await identity_service.ensure_identity(user_id, ip=ip)
    if onboarding.status == OnboardingStatus.NOT_STARTED.value:
        await _mark(user_id, {"status": OnboardingStatus.IN_PROGRESS.value, "steps.identity": True})
        await db.users.update_one(
            {"_id": user_id},
            {"$set": {"onboarding_status": OnboardingStatus.IN_PROGRESS.value, "updated_at": utcnow_iso()}},
        )
    else:
        await _mark(user_id, {"steps.identity": True})
    return {"onboarding": await get_onboarding(user_id), "identity": identity}


async def save_profile(user_id: str, tagline, country, ip=None):
    await identity_service.ensure_identity(user_id, ip=ip)
    updates = {"updated_at": utcnow_iso()}
    if tagline is not None:
        updates["tagline"] = tagline.strip()
    if country is not None:
        updates["country"] = country.strip()
    await db.alexander_identities.update_one({"user_id": user_id}, {"$set": updates})
    await _mark(user_id, {"steps.profile": True, "status": OnboardingStatus.IN_PROGRESS.value})
    await audit_service.record(audit_service.PROFILE_UPDATED, actor_user_id=user_id, ip=ip)
    return await identity_service.get_identity(user_id)


async def save_avatar(user_id: str, *, preset_id=None, media_path=None, ip=None):
    avatar = await avatar_service.set_avatar(
        user_id, preset_id=preset_id, media_path=media_path, ip=ip
    )
    await _mark(user_id, {"steps.avatar": True, "status": OnboardingStatus.IN_PROGRESS.value})
    return avatar


async def complete(user_id: str, ip=None) -> dict:
    """Initializes identity + avatar + wallet + initial allocation. Idempotent."""
    onboarding = await get_onboarding(user_id)
    identity = await identity_service.ensure_identity(user_id, ip=ip)
    avatar = await avatar_service.ensure_avatar(user_id)
    wallet = await wallet_service.ensure_wallet(user_id, ip=ip)

    from . import citizen_world_service
    await citizen_world_service.ensure_citizen_world(user_id, ip=ip)

    # Phase 5: the citizen becomes part of the digital society. Never fatal.
    try:
        from . import badge_service, career_service, citizen_service
        await citizen_service.ensure_profile(user_id)
        await badge_service.sync(user_id)
        # Phase 6: the citizen's career record begins with their digital life.
        await career_service.ensure_career(user_id)
    except Exception:  # pragma: no cover - social must never block onboarding
        pass

    if onboarding.status != OnboardingStatus.COMPLETED.value:
        now = utcnow_iso()
        await _mark(user_id, {
            "status": OnboardingStatus.COMPLETED.value,
            "completed_at": now,
            "steps.identity": True,
            "steps.profile": True,
            "steps.avatar": True,
            "steps.initialized": True,
        })
        await db.users.update_one(
            {"_id": user_id},
            {"$set": {"onboarding_status": OnboardingStatus.COMPLETED.value, "updated_at": now}},
        )
        await audit_service.record(
            audit_service.ONBOARDING_COMPLETED, actor_user_id=user_id, ip=ip
        )

    return {
        "onboarding": await get_onboarding(user_id),
        "identity": identity,
        "avatar": avatar,
        "wallet": wallet,
    }
