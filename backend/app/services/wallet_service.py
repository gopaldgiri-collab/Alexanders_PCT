"""Wallet lifecycle. All balance changes are delegated to the economy service."""
from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..models import AlexAllocation, Wallet, WalletStatus
from . import audit_service, economy_service

INITIAL_ALLOCATION_TYPE = "INITIAL_PLAYER_ALLOCATION"


async def get_wallet(user_id: str) -> Wallet | None:
    return await economy_service.get_wallet(user_id)


async def ensure_wallet(user_id: str, ip: str | None = None) -> Wallet:
    """Creates the wallet and performs the one-time initial allocation.

    Idempotent at three levels: a unique wallet index per user/currency, a unique
    allocation record, and an idempotency key on the ledger transaction. A user
    can therefore never receive a second founding allocation.
    """
    wallet = await get_wallet(user_id)
    if wallet is None:
        wallet = Wallet(
            user_id=user_id, currency=config.CURRENCY_CODE,
            available="0", locked="0", balance="0", status=WalletStatus.ACTIVE.value,
        )
        try:
            await db.wallets.insert_one(wallet.to_mongo())
            await audit_service.record(audit_service.WALLET_CREATED, actor_user_id=user_id, ip=ip)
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

    transaction = await economy_service.allocate_initial(user_id, ip=ip)
    await db.wallets.update_one(
        {"user_id": user_id}, {"$set": {"initialized_at": transaction.completed_at}}
    )
    await audit_service.record(
        audit_service.INITIAL_ALLOCATION,
        actor_user_id=user_id,
        metadata={
            "amount": amount,
            "currency": config.CURRENCY_CODE,
            "allocation_type": INITIAL_ALLOCATION_TYPE,
            "reason": allocation.reason,
            "transaction_id": transaction.id,
        },
        ip=ip,
    )
    return await get_wallet(user_id)
