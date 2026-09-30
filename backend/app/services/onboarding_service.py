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


async def save_people(user_id: str, payload, ip=None) -> dict:
    """People-first onboarding: about you, what you're looking for, interests, intro."""
    from . import profile_service
    await identity_service.ensure_identity(user_id, ip=ip)
    result = await profile_service.update_profile(user_id, payload, ip=ip)
    steps = {"status": OnboardingStatus.IN_PROGRESS.value}
    if payload.birth_date or payload.home_city or payload.languages is not None:
        steps["steps.about"] = True
    if payload.looking_for is not None:
        steps["steps.looking_for"] = True
    if payload.interests is not None:
        steps["steps.interests"] = True
    if payload.intro is not None or payload.headline is not None:
        steps["steps.profile"] = True
    onboarding = await get_onboarding(user_id)
    if onboarding.status == OnboardingStatus.COMPLETED.value:
        steps.pop("status")
    await _mark(user_id, steps)
    return result


async def complete(user_id: str, ip=None) -> dict:
    """Initializes identity + avatar + wallet + initial allocation. Idempotent."""
    onboarding = await get_onboarding(user_id)
    if onboarding.status != OnboardingStatus.COMPLETED.value:
        # Alexanders.life is 18+: a new member must confirm an adult date of birth.
        from ..errors import invalid_request
        from . import profile_service
        profile = await db.citizen_profiles.find_one({"user_id": user_id}, {"birth_date": 1})
        age = profile_service.age_from((profile or {}).get("birth_date"))
        if age is None or age < 18:
            raise invalid_request("Tell us your date of birth — Alexanders.life is for adults 18+.")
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
        try:
            from . import invite_service
            await invite_service.on_onboarded(user_id)
        except Exception:  # pragma: no cover - growth tracking must never block onboarding
            pass

    return {
        "onboarding": await get_onboarding(user_id),
        "identity": identity,
        "avatar": avatar,
        "wallet": wallet,
    }
