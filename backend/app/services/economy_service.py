"""Authoritative ALEX economy engine.

Every balance change in Alexander flows through this module:

    USER -> WALLET -> ECONOMY SERVICE -> TRANSACTION -> LEDGER -> BALANCE

Rules enforced here (never in routers, never on the client):
  * available balance may never go negative
  * completed transactions are immutable — corrections use a REVERSAL
  * all balance-changing operations are idempotent by idempotency key
  * concurrent operations are serialized with optimistic compare-and-swap
  * a failed leg of a transfer is compensated so no partial transfer survives

MongoDB here is a standalone deployment (no multi-document transactions), so
atomicity is achieved with conditional single-document updates plus
compensation, and integrity is verifiable through the double-entry ledger.
"""
import uuid
from datetime import datetime, timedelta, timezone

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    insufficient_balance, invalid_amount, invalid_currency, invalid_recipient,
    self_transfer, transaction_failed, transaction_limit_exceeded, wallet_frozen,
    wallet_not_active,
)
from ..models import (
    LedgerDirection, LedgerEntry, Transaction, TransactionStatus, TransactionType,
    Wallet, WalletStatus, new_id, utcnow_iso,
)
from . import audit_service

CLIENT_INITIATED_TYPES = {TransactionType.TRANSFER.value}


# ---------------------------------------------------------------------------
# Amount handling — exact integers only
# ---------------------------------------------------------------------------

def parse_amount(value) -> int:
    if isinstance(value, bool):
        raise invalid_amount()
    if isinstance(value, int):
        text = str(value)
    elif isinstance(value, str):
        text = value.replace(",", "").replace("_", "").strip()
    else:
        raise invalid_amount()
    if not text or not text.isdigit():
        raise invalid_amount()
    if len(text.lstrip("0")) > config.MAX_TRANSACTION_DIGITS:
        raise invalid_amount("That amount is too large.")
    amount = int(text)
    if amount <= 0:
        raise invalid_amount()
    return amount


def check_currency(currency: str):
    if currency != config.CURRENCY_CODE:
        raise invalid_currency()


# ---------------------------------------------------------------------------
# Wallet access
# ---------------------------------------------------------------------------

async def get_wallet(user_id: str) -> Wallet | None:
    return Wallet.from_mongo(
        await db.wallets.find_one({"user_id": user_id, "currency": config.CURRENCY_CODE})
    )


async def require_active_wallet(user_id: str, *, owner: bool) -> Wallet:
    wallet = await get_wallet(user_id)
    if wallet is None:
        raise wallet_not_active(
            "Your wallet is not ready yet." if owner else "The recipient cannot receive ALEX yet."
        )
    if wallet.status == WalletStatus.FROZEN.value:
        raise wallet_frozen(
            "Your wallet is frozen." if owner else "The recipient's wallet is frozen."
        )
    if wallet.status != WalletStatus.ACTIVE.value:
        raise wallet_not_active()
    return wallet


def wallet_view(wallet: Wallet) -> dict:
    return {
        "wallet_id": wallet.id,
        "currency": wallet.currency,
        "available": wallet.available,
        "locked": wallet.locked,
        "total": wallet.total,
        "balance": wallet.total,
        "status": wallet.status,
        "initialized_at": wallet.initialized_at,
        "created_at": wallet.created_at,
        "updated_at": wallet.updated_at,
    }


# ---------------------------------------------------------------------------
# Atomic balance mutation (optimistic compare-and-swap)
# ---------------------------------------------------------------------------

async def _shift_balance(user_id: str, *, available_delta: int = 0, locked_delta: int = 0,
                         allow_frozen: bool = False) -> Wallet:
    for _ in range(config.BALANCE_CAS_MAX_ATTEMPTS):
        wallet = await get_wallet(user_id)
        if wallet is None:
            raise wallet_not_active("Wallet not found.")
        if not allow_frozen and wallet.status != WalletStatus.ACTIVE.value:
            raise wallet_frozen() if wallet.status == WalletStatus.FROZEN.value else wallet_not_active()

        available = int(wallet.available) + available_delta
        locked = int(wallet.locked) + locked_delta
        if available < 0:
            raise insufficient_balance()
        if locked < 0:
            raise transaction_failed("Locked balance cannot go negative.")

        result = await db.wallets.update_one(
            {
                "_id": wallet.id,
                "available": wallet.available,
                "locked": wallet.locked,
            },
            {"$set": {
                "available": str(available),
                "locked": str(locked),
                "balance": str(available + locked),
                "updated_at": utcnow_iso(),
            }},
        )
        if result.modified_count == 1:
            return await get_wallet(user_id)
    # Someone else kept winning the race — safer to fail than to guess.
    raise transaction_failed("The wallet is busy. Please try again.")


# ---------------------------------------------------------------------------
# Transaction + ledger records
# ---------------------------------------------------------------------------

async def _open_transaction(**fields) -> tuple[Transaction, bool]:
    """Creates a PENDING transaction. Returns (transaction, already_existed)."""
    transaction = Transaction(**fields)
    try:
        await db.transactions.insert_one(transaction.to_mongo())
    except DuplicateKeyError:
        existing = await db.transactions.find_one({"idempotency_key": transaction.idempotency_key})
        return Transaction.from_mongo(existing), True
    return transaction, False


async def _write_ledger_entry(transaction: Transaction, *, wallet: Wallet, direction: str):
    entry = LedgerEntry(
        transaction_id=transaction.id,
        wallet_id=wallet.id,
        user_id=wallet.user_id,
        direction=direction,
        amount=transaction.amount,
        balance_after=wallet.total,
        currency=transaction.currency,
        transaction_type=transaction.transaction_type,
        reference_type=transaction.reference_type,
        reference_id=transaction.reference_id,
    )
    try:
        await db.ledger_entries.insert_one(entry.to_mongo())
    except DuplicateKeyError:
        pass  # replay of the same leg — the ledger already holds it


async def _finalize(transaction_id: str, status: str, failure_reason: str | None = None) -> Transaction:
    updates = {"status": status, "updated_at": utcnow_iso()}
    if status == TransactionStatus.COMPLETED.value:
        updates["completed_at"] = utcnow_iso()
    if failure_reason:
        updates["failure_reason"] = failure_reason
    # Only a PENDING transaction may be finalized — completed records are immutable.
    await db.transactions.update_one(
        {"_id": transaction_id, "status": TransactionStatus.PENDING.value}, {"$set": updates}
    )
    return Transaction.from_mongo(await db.transactions.find_one({"_id": transaction_id}))


# ---------------------------------------------------------------------------
# Internal operations — server-side callers only, never exposed to clients
# ---------------------------------------------------------------------------

async def credit(user_id: str, amount, *, transaction_type: str, idempotency_key: str,
                 reference_type: str | None = None, reference_id: str | None = None,
                 description: str | None = None, metadata: dict | None = None,
                 actor_user_id: str | None = None, ip: str | None = None) -> Transaction:
    value = parse_amount(amount)
    wallet = await get_wallet(user_id)
    if wallet is None:
        raise wallet_not_active("Wallet not found.")

    transaction, existed = await _open_transaction(
        idempotency_key=idempotency_key,
        currency=config.CURRENCY_CODE,
        amount=str(value),
        transaction_type=transaction_type,
        receiver_user_id=user_id,
        receiver_wallet_id=wallet.id,
        reference_type=reference_type,
        reference_id=reference_id,
        description=description,
        metadata=metadata or {},
    )
    if existed:
        return transaction

    try:
        wallet = await _shift_balance(user_id, available_delta=value, allow_frozen=True)
    except Exception as exc:
        await _finalize(transaction.id, TransactionStatus.FAILED.value, str(getattr(exc, "detail", exc)))
        raise
    await _write_ledger_entry(transaction, wallet=wallet, direction=LedgerDirection.CREDIT.value)
    completed = await _finalize(transaction.id, TransactionStatus.COMPLETED.value)
    await audit_service.record(
        "ALEX_CREDIT", actor_user_id=actor_user_id or user_id, target_user_id=user_id,
        metadata={"transaction_id": completed.id, "amount": completed.amount,
                  "transaction_type": transaction_type}, ip=ip,
    )
    return completed


async def debit(user_id: str, amount, *, transaction_type: str, idempotency_key: str,
                reference_type: str | None = None, reference_id: str | None = None,
                description: str | None = None, metadata: dict | None = None,
                actor_user_id: str | None = None, ip: str | None = None) -> Transaction:
    value = parse_amount(amount)
    wallet = await require_active_wallet(user_id, owner=True)

    transaction, existed = await _open_transaction(
        idempotency_key=idempotency_key,
        currency=config.CURRENCY_CODE,
        amount=str(value),
        transaction_type=transaction_type,
        sender_user_id=user_id,
        sender_wallet_id=wallet.id,
        reference_type=reference_type,
        reference_id=reference_id,
        description=description,
        metadata=metadata or {},
    )
    if existed:
        return transaction

    try:
        wallet = await _shift_balance(user_id, available_delta=-value)
    except Exception as exc:
        await _finalize(transaction.id, TransactionStatus.FAILED.value, str(getattr(exc, "detail", exc)))
        raise
    await _write_ledger_entry(transaction, wallet=wallet, direction=LedgerDirection.DEBIT.value)
    completed = await _finalize(transaction.id, TransactionStatus.COMPLETED.value)
    await audit_service.record(
        "ALEX_DEBIT", actor_user_id=actor_user_id or user_id, target_user_id=user_id,
        metadata={"transaction_id": completed.id, "amount": completed.amount,
                  "transaction_type": transaction_type}, ip=ip,
    )
    return completed


async def allocate_initial(user_id: str, ip: str | None = None) -> Transaction:
    """One-time founding allocation. Idempotent for the lifetime of the account."""
    return await credit(
        user_id, config.INITIAL_ALEX_BALANCE,
        transaction_type=TransactionType.INITIAL_ALLOCATION.value,
        idempotency_key=f"initial-allocation:{user_id}",
        reference_type="SYSTEM", reference_id="INITIAL_ALLOCATION",
        description="Founding player allocation", ip=ip,
    )


# ---------------------------------------------------------------------------
# Lock / unlock foundation (used by later phases for reservations)
# ---------------------------------------------------------------------------

async def lock(user_id: str, amount, *, idempotency_key: str, reference_type=None,
               reference_id=None, description=None) -> Transaction:
    value = parse_amount(amount)
    wallet = await require_active_wallet(user_id, owner=True)
    transaction, existed = await _open_transaction(
        idempotency_key=idempotency_key, currency=config.CURRENCY_CODE, amount=str(value),
        transaction_type=TransactionType.LOCK.value, sender_user_id=user_id,
        sender_wallet_id=wallet.id, reference_type=reference_type, reference_id=reference_id,
        description=description,
    )
    if existed:
        return transaction
    try:
        await _shift_balance(user_id, available_delta=-value, locked_delta=value)
    except Exception as exc:
        await _finalize(transaction.id, TransactionStatus.FAILED.value, str(getattr(exc, "detail", exc)))
        raise
    # Locking moves ALEX inside one wallet; the total is unchanged, so no ledger entry.
    return await _finalize(transaction.id, TransactionStatus.COMPLETED.value)


async def unlock(user_id: str, amount, *, idempotency_key: str, reference_type=None,
                 reference_id=None, description=None) -> Transaction:
    value = parse_amount(amount)
    wallet = await require_active_wallet(user_id, owner=True)
    transaction, existed = await _open_transaction(
        idempotency_key=idempotency_key, currency=config.CURRENCY_CODE, amount=str(value),
        transaction_type=TransactionType.UNLOCK.value, receiver_user_id=user_id,
        receiver_wallet_id=wallet.id, reference_type=reference_type, reference_id=reference_id,
        description=description,
    )
    if existed:
        return transaction
    try:
        await _shift_balance(user_id, available_delta=value, locked_delta=-value)
    except Exception as exc:
        await _finalize(transaction.id, TransactionStatus.FAILED.value, str(getattr(exc, "detail", exc)))
        raise
    return await _finalize(transaction.id, TransactionStatus.COMPLETED.value)


# ---------------------------------------------------------------------------
# Player-initiated transfer
# ---------------------------------------------------------------------------

async def _sent_last_24h(user_id: str) -> int:
    since = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    cursor = db.transactions.find(
        {
            "sender_user_id": user_id,
            "transaction_type": TransactionType.TRANSFER.value,
            "status": TransactionStatus.COMPLETED.value,
            "created_at": {"$gte": since},
        },
        {"amount": 1},
    )
    total = 0
    async for doc in cursor:
        total += int(doc["amount"])
    return total


async def transfer(sender_user_id: str, recipient_alexander_id: str, amount, *,
                   message: str | None = None, idempotency_key: str | None = None,
                   ip: str | None = None) -> Transaction:
    value = parse_amount(amount)
    if value < config.MIN_TRANSFER_ALEX:
        raise transaction_limit_exceeded(
            f"The minimum transfer is {config.MIN_TRANSFER_ALEX:,} ALEX."
        )
    if value > config.MAX_TRANSFER_ALEX:
        raise transaction_limit_exceeded(
            f"The maximum single transfer is {config.MAX_TRANSFER_ALEX:,} ALEX."
        )

    recipient = await db.alexander_identities.find_one(
        {"alexander_id": recipient_alexander_id.strip()}
    )
    if not recipient:
        raise invalid_recipient()
    receiver_user_id = recipient["user_id"]
    if receiver_user_id == sender_user_id:
        raise self_transfer()

    sender_identity = await db.alexander_identities.find_one({"user_id": sender_user_id})
    sender_wallet = await require_active_wallet(sender_user_id, owner=True)
    receiver_wallet = await require_active_wallet(receiver_user_id, owner=False)

    if int(sender_wallet.available) < value:
        raise insufficient_balance()

    if await _sent_last_24h(sender_user_id) + value > config.DAILY_TRANSFER_LIMIT_ALEX:
        raise transaction_limit_exceeded(
            f"This exceeds your daily transfer limit of {config.DAILY_TRANSFER_LIMIT_ALEX:,} ALEX."
        )

    transaction, existed = await _open_transaction(
        idempotency_key=idempotency_key or f"transfer:{uuid.uuid4()}",
        currency=config.CURRENCY_CODE,
        amount=str(value),
        transaction_type=TransactionType.TRANSFER.value,
        sender_user_id=sender_user_id,
        sender_wallet_id=sender_wallet.id,
        sender_alexander_id=sender_identity.get("alexander_id") if sender_identity else None,
        receiver_user_id=receiver_user_id,
        receiver_wallet_id=receiver_wallet.id,
        receiver_alexander_id=recipient["alexander_id"],
        reference_type="PLAYER_TRANSFER",
        reference_id=None,
        description=(message or "").strip() or None,
    )
    if existed:
        # Same idempotency key: return the original outcome, never move ALEX twice.
        return transaction

    # Leg 1 — debit the sender.
    try:
        sender_wallet = await _shift_balance(sender_user_id, available_delta=-value)
    except Exception as exc:
        await _finalize(transaction.id, TransactionStatus.FAILED.value, str(getattr(exc, "detail", exc)))
        raise
    await _write_ledger_entry(transaction, wallet=sender_wallet, direction=LedgerDirection.DEBIT.value)

    # Leg 2 — credit the recipient. On failure, compensate the sender immediately.
    try:
        receiver_wallet = await _shift_balance(receiver_user_id, available_delta=value)
    except Exception:
        restored = await _shift_balance(sender_user_id, available_delta=value, allow_frozen=True)
        compensation, _ = await _open_transaction(
            idempotency_key=f"compensation:{transaction.id}",
            currency=config.CURRENCY_CODE, amount=str(value),
            transaction_type=TransactionType.REVERSAL.value,
            receiver_user_id=sender_user_id, receiver_wallet_id=sender_wallet.id,
            receiver_alexander_id=transaction.sender_alexander_id,
            reference_type="COMPENSATION", reference_id=transaction.id,
            description="Automatic compensation for a failed transfer",
            reverses_transaction_id=transaction.id,
        )
        await _write_ledger_entry(compensation, wallet=restored, direction=LedgerDirection.CREDIT.value)
        await _finalize(compensation.id, TransactionStatus.COMPLETED.value)
        await _finalize(transaction.id, TransactionStatus.FAILED.value, "Recipient credit failed")
        raise transaction_failed()

    await _write_ledger_entry(transaction, wallet=receiver_wallet, direction=LedgerDirection.CREDIT.value)
    completed = await _finalize(transaction.id, TransactionStatus.COMPLETED.value)
    await audit_service.record(
        "ALEX_TRANSFER", actor_user_id=sender_user_id, target_user_id=receiver_user_id,
        metadata={"transaction_id": completed.id, "amount": completed.amount,
                  "recipient": completed.receiver_alexander_id}, ip=ip,
    )
    return completed


# ---------------------------------------------------------------------------
# Reversal foundation (server-side only; refunds in later phases build on this)
# ---------------------------------------------------------------------------

async def reverse(transaction_id: str, *, reason: str, actor_user_id: str | None = None,
                  ip: str | None = None) -> Transaction:
    original = Transaction.from_mongo(await db.transactions.find_one({"_id": transaction_id}))
    if original is None:
        raise transaction_failed("Original transaction not found.")
    if original.status != TransactionStatus.COMPLETED.value:
        raise transaction_failed("Only completed transactions can be reversed.")

    value = int(original.amount)
    # The original record is never modified; the reversal is a new transaction.
    reversal, existed = await _open_transaction(
        idempotency_key=f"reversal:{original.id}",
        currency=original.currency, amount=original.amount,
        transaction_type=TransactionType.REVERSAL.value,
        sender_user_id=original.receiver_user_id, sender_wallet_id=original.receiver_wallet_id,
        sender_alexander_id=original.receiver_alexander_id,
        receiver_user_id=original.sender_user_id, receiver_wallet_id=original.sender_wallet_id,
        receiver_alexander_id=original.sender_alexander_id,
        reference_type="REVERSAL", reference_id=original.id,
        description=reason, reverses_transaction_id=original.id,
    )
    if existed:
        return reversal

    if original.receiver_user_id:
        debited = await _shift_balance(original.receiver_user_id, available_delta=-value,
                                       allow_frozen=True)
        await _write_ledger_entry(reversal, wallet=debited, direction=LedgerDirection.DEBIT.value)
    if original.sender_user_id:
        credited = await _shift_balance(original.sender_user_id, available_delta=value,
                                        allow_frozen=True)
        await _write_ledger_entry(reversal, wallet=credited, direction=LedgerDirection.CREDIT.value)

    completed = await _finalize(reversal.id, TransactionStatus.COMPLETED.value)
    await audit_service.record(
        "ALEX_REVERSAL", actor_user_id=actor_user_id, target_user_id=original.sender_user_id,
        metadata={"transaction_id": completed.id, "reverses": original.id, "reason": reason}, ip=ip,
    )
    return completed


def limits() -> dict:
    return {
        "currency": config.CURRENCY_CODE,
        "decimals": config.CURRENCY_DECIMALS,
        "min_transfer": str(config.MIN_TRANSFER_ALEX),
        "max_transfer": str(config.MAX_TRANSFER_ALEX),
        "daily_transfer_limit": str(config.DAILY_TRANSFER_LIMIT_ALEX),
        "message_max_length": config.TRANSFER_MESSAGE_MAX_LENGTH,
    }


# ---------------------------------------------------------------------------
# Marketplace settlement — called by the marketplace service only.
# The marketplace never touches wallet documents itself.
# ---------------------------------------------------------------------------

async def settle_order(*, order_id: str, buyer_user_id: str, seller_user_id: str | None,
                       amount, buyer_alexander_id: str | None = None,
                       seller_alexander_id: str | None = None,
                       description: str | None = None, ip: str | None = None):
    """Debits the buyer and credits the seller for a marketplace order.

    Returns (purchase_transaction, sale_transaction | None). If the seller credit
    fails, the buyer debit is reversed so no ALEX is stranded. A primary-market
    asset (seller_user_id is None) has no credit leg — the ALEX is retired by the
    world, which the ledger records explicitly.
    """
    value = parse_amount(amount)

    purchase = await debit(
        buyer_user_id, value,
        transaction_type=TransactionType.MARKETPLACE_PURCHASE.value,
        idempotency_key=f"order:{order_id}:purchase",
        reference_type="MARKETPLACE_ORDER", reference_id=order_id,
        description=description, metadata={"counterparty": seller_alexander_id or "ALEXANDER"},
        ip=ip,
    )

    if seller_user_id is None:
        return purchase, None

    try:
        sale = await credit(
            seller_user_id, value,
            transaction_type=TransactionType.MARKETPLACE_SALE.value,
            idempotency_key=f"order:{order_id}:sale",
            reference_type="MARKETPLACE_ORDER", reference_id=order_id,
            description=description, metadata={"counterparty": buyer_alexander_id},
            ip=ip,
        )
    except Exception:
        await reverse(purchase.id, reason=f"Marketplace order {order_id} settlement failed",
                      actor_user_id=buyer_user_id, ip=ip)
        raise transaction_failed()

    return purchase, sale
