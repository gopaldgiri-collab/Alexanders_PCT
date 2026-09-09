"""Safe, idempotent upgrades of existing Phase 1 data. Never resets users or balances."""
import logging

from pymongo.errors import DuplicateKeyError

from . import config
from .db import db
from .models import (
    LedgerDirection, LedgerEntry, Transaction, TransactionStatus, TransactionType, utcnow_iso,
)

logger = logging.getLogger("alexander.migrations")


async def upgrade_wallets_to_phase2():
    """Adds available/locked to Phase 1 wallets, preserving the existing balance."""
    updated = 0
    cursor = db.wallets.find({"available": {"$exists": False}})
    async for wallet in cursor:
        balance = str(wallet.get("balance", "0"))
        await db.wallets.update_one(
            {"_id": wallet["_id"]},
            {"$set": {"available": balance, "locked": "0", "balance": balance,
                      "updated_at": utcnow_iso()}},
        )
        updated += 1
    if updated:
        logger.info("Upgraded %s Phase 1 wallet(s) to the Phase 2 structure", updated)
    return updated


async def backfill_initial_allocation_ledger():
    """Brings the Phase 1 initial allocations into the immutable ledger.

    Balances are never changed here — only the missing ledger/transaction records
    are written, so the existing 1,000,000 ALEX stops looking like it appeared
    from nowhere.
    """
    created = 0
    cursor = db.alex_allocations.find({})
    async for allocation in cursor:
        user_id = allocation["user_id"]
        key = f"initial-allocation:{user_id}"
        if await db.transactions.find_one({"idempotency_key": key}, {"_id": 1}):
            continue
        wallet = await db.wallets.find_one({"user_id": user_id})
        if not wallet:
            continue

        transaction = Transaction(
            idempotency_key=key,
            currency=allocation.get("currency", config.CURRENCY_CODE),
            amount=str(allocation["amount"]),
            transaction_type=TransactionType.INITIAL_ALLOCATION.value,
            status=TransactionStatus.COMPLETED.value,
            receiver_user_id=user_id,
            receiver_wallet_id=wallet["_id"],
            reference_type="SYSTEM",
            reference_id="INITIAL_ALLOCATION",
            description=allocation.get("reason", "Founding player allocation"),
            created_at=allocation.get("created_at", utcnow_iso()),
            completed_at=allocation.get("created_at", utcnow_iso()),
        )
        try:
            await db.transactions.insert_one(transaction.to_mongo())
        except DuplicateKeyError:
            continue

        entry = LedgerEntry(
            transaction_id=transaction.id,
            wallet_id=wallet["_id"],
            user_id=user_id,
            direction=LedgerDirection.CREDIT.value,
            amount=transaction.amount,
            balance_after=str(transaction.amount),
            currency=transaction.currency,
            transaction_type=transaction.transaction_type,
            reference_type="SYSTEM",
            reference_id="INITIAL_ALLOCATION",
            created_at=transaction.created_at,
        )
        try:
            await db.ledger_entries.insert_one(entry.to_mongo())
        except DuplicateKeyError:
            pass
        created += 1
    if created:
        logger.info("Backfilled %s initial allocation ledger record(s)", created)
    return created


async def backfill_social_settings():
    """Adds the Phase 5 privacy fields to existing settings documents.

    Only missing fields are written: no existing citizen choice is overwritten
    and no record is ever deleted or reset.
    """
    defaults = {
        "profile_visibility": config.DEFAULT_PROFILE_VISIBILITY,
        "discoverable": True,
        "show_current_city": True,
        "show_online_status": True,
        "allow_connection_requests": config.DEFAULT_CONNECTION_PERMISSION,
        "allow_messages_from": config.DEFAULT_MESSAGE_PERMISSION,
        "show_asset_showcase": True,
        "show_badges": True,
        # Visited locations stay private by default.
        "show_visited_locations": False,
        "show_activity": True,
        "show_connection_counts": True,
    }
    updated = 0
    for field, value in defaults.items():
        result = await db.settings.update_many(
            {field: {"$exists": False}},
            {"$set": {field: value, "updated_at": utcnow_iso()}},
        )
        updated += result.modified_count
    if updated:
        logger.info("Backfilled %s Phase 5 social privacy field(s)", updated)
    return updated


async def run_all():
    await upgrade_wallets_to_phase2()
    await backfill_initial_allocation_ledger()
    await backfill_social_settings()
