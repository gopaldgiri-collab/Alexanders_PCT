import secrets

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import identity_unavailable
from ..models import AlexanderIdentity
from . import audit_service


def _candidate() -> str:
    letter = secrets.choice(config.ALEXANDER_ID_LETTERS)
    number = secrets.randbelow(
        config.ALEXANDER_ID_MAX_NUMBER - config.ALEXANDER_ID_MIN_NUMBER + 1
    ) + config.ALEXANDER_ID_MIN_NUMBER
    sep = config.ALEXANDER_ID_SEPARATOR
    return f"{config.ALEXANDER_ID_PREFIX}{sep}{letter}{sep}{number}"


async def get_identity(user_id: str) -> AlexanderIdentity | None:
    return AlexanderIdentity.from_mongo(await db.alexander_identities.find_one({"user_id": user_id}))


async def get_by_alexander_id(alexander_id: str) -> AlexanderIdentity | None:
    return AlexanderIdentity.from_mongo(
        await db.alexander_identities.find_one({"alexander_id": alexander_id})
    )


async def ensure_identity(user_id: str, ip: str | None = None) -> AlexanderIdentity:
    """Server-authoritative, unique and idempotent Alexander ID assignment."""
    existing = await get_identity(user_id)
    if existing:
        return existing

    for _ in range(config.ALEXANDER_ID_MAX_ATTEMPTS):
        identity = AlexanderIdentity(user_id=user_id, alexander_id=_candidate())
        try:
            await db.alexander_identities.insert_one(identity.to_mongo())
        except DuplicateKeyError:
            existing = await get_identity(user_id)
            if existing:
                return existing
            continue
        await audit_service.record(
            audit_service.IDENTITY_CREATED,
            actor_user_id=user_id,
            metadata={"alexander_id": identity.alexander_id},
            ip=ip,
        )
        return identity
    raise identity_unavailable()
