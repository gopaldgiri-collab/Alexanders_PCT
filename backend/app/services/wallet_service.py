from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..models import AlexAllocation, Wallet, utcnow_iso
from . import audit_service

INITIAL_ALLOCATION_TYPE = "INITIAL_PLAYER_ALLOCATION"


async def get_wallet(user_id: str) -> Wallet | None:
    return Wallet.from_mongo(await db.wallets.find_one({"user_id": user_id}))


async def ensure_wallet(user_id: str, ip: str | None = None) -> Wallet:
    """Creates the wallet and performs the one-time initial allocation.

    Idempotent: unique indexes on wallets.user_id and
    (alex_allocations.user_id, allocation_type) make double allocation impossible.
    """
    wallet = await get_wallet(user_id)
    if wallet is None:
        wallet = Wallet(user_id=user_id, currency=config.CURRENCY_CODE, balance="0")
        try:
            await db.wallets.insert_one(wallet.to_mongo())
            await audit_service.record(
                audit_service.WALLET_CREATED, actor_user_id=user_id, ip=ip
            )
        except DuplicateKeyError:
            wallet = await get_wallet(user_id)

    amount = str(config.INITIAL_ALEX_BALANCE)
    allocation = AlexAllocation(
        user_id=user_id, amount=amount, currency=config.CURRENCY_CODE,
        allocation_type=INITIAL_ALLOCATION_TYPE,
    )
    try:
        await db.alex_allocations.insert_one(allocation.to_mongo())
    except DuplicateKeyError:
        return await get_wallet(user_id)

    now = utcnow_iso()
    await db.wallets.update_one(
        {"user_id": user_id},
        {"$set": {"balance": amount, "initialized_at": now, "updated_at": now}},
    )
    await audit_service.record(
        audit_service.INITIAL_ALLOCATION,
        actor_user_id=user_id,
        metadata={
            "amount": amount,
            "currency": config.CURRENCY_CODE,
            "allocation_type": INITIAL_ALLOCATION_TYPE,
            "reason": allocation.reason,
        },
        ip=ip,
    )
    return await get_wallet(user_id)
