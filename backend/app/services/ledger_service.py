"""Read-side of the ledger: history, transaction views and reconciliation."""
from .. import config
from ..db import db
from ..models import LedgerDirection, Transaction, TransactionStatus, TransactionType

FILTERS = ("ALL", "RECEIVED", "SENT", "SYSTEM", "PENDING", "FAILED")

SYSTEM_TYPES = [
    TransactionType.INITIAL_ALLOCATION.value,
    TransactionType.CREDIT.value,
    TransactionType.DEBIT.value,
    TransactionType.REVERSAL.value,
    TransactionType.LOCK.value,
    TransactionType.UNLOCK.value,
]


def _query(user_id: str, kind: str) -> dict:
    mine = [{"sender_user_id": user_id}, {"receiver_user_id": user_id}]
    if kind == "RECEIVED":
        return {"receiver_user_id": user_id, "status": TransactionStatus.COMPLETED.value}
    if kind == "SENT":
        return {"sender_user_id": user_id, "status": TransactionStatus.COMPLETED.value}
    if kind == "SYSTEM":
        return {"$or": mine, "transaction_type": {"$in": SYSTEM_TYPES}}
    if kind == "PENDING":
        return {"$or": mine, "status": TransactionStatus.PENDING.value}
    if kind == "FAILED":
        return {"$or": mine, "status": TransactionStatus.FAILED.value}
    return {"$or": mine}


def transaction_view(transaction: Transaction, viewer_user_id: str) -> dict:
    incoming = transaction.receiver_user_id == viewer_user_id
    counterparty = (
        transaction.sender_alexander_id if incoming else transaction.receiver_alexander_id
    )
    return {
        "transaction_id": transaction.id,
        "direction": LedgerDirection.CREDIT.value if incoming else LedgerDirection.DEBIT.value,
        "signed_amount": ("+" if incoming else "-") + transaction.amount,
        "amount": transaction.amount,
        "currency": transaction.currency,
        "transaction_type": transaction.transaction_type,
        "status": transaction.status,
        "counterparty_alexander_id": counterparty,
        "reference_type": transaction.reference_type,
        "reference_id": transaction.reference_id,
        "description": transaction.description,
        "created_at": transaction.created_at,
        "completed_at": transaction.completed_at,
        "failure_reason": transaction.failure_reason,
        "reverses_transaction_id": transaction.reverses_transaction_id,
    }


async def history(user_id: str, *, kind: str = "ALL", cursor: str | None = None,
                  limit: int = config.TRANSACTION_PAGE_SIZE) -> dict:
    """Cursor pagination on created_at — designed for high future volume."""
    limit = max(1, min(limit, config.TRANSACTION_PAGE_MAX_SIZE))
    query = _query(user_id, kind if kind in FILTERS else "ALL")
    if cursor:
        query = {"$and": [query, {"created_at": {"$lt": cursor}}]}

    docs = await db.transactions.find(query).sort("created_at", -1).to_list(limit + 1)
    has_more = len(docs) > limit
    docs = docs[:limit]
    items = [transaction_view(Transaction.from_mongo(d), user_id) for d in docs]
    return {
        "items": items,
        "next_cursor": docs[-1]["created_at"] if (has_more and docs) else None,
        "has_more": has_more,
        "filter": kind if kind in FILTERS else "ALL",
    }


async def get_own_transaction(user_id: str, transaction_id: str) -> dict | None:
    doc = await db.transactions.find_one({
        "_id": transaction_id,
        "$or": [{"sender_user_id": user_id}, {"receiver_user_id": user_id}],
    })
    if not doc:
        return None
    return transaction_view(Transaction.from_mongo(doc), user_id)


async def wallet_ledger_total(wallet_id: str) -> int:
    total = 0
    cursor = db.ledger_entries.find({"wallet_id": wallet_id}, {"direction": 1, "amount": 1})
    async for entry in cursor:
        amount = int(entry["amount"])
        total += amount if entry["direction"] == LedgerDirection.CREDIT.value else -amount
    return total


async def reconcile(limit: int = 500) -> dict:
    """Internal integrity check: wallet totals must equal net ledger activity."""
    mismatches = []
    checked = 0
    recorded_total = 0
    cursor = db.wallets.find({}).limit(limit)
    async for wallet in cursor:
        checked += 1
        total = int(wallet.get("available", "0")) + int(wallet.get("locked", "0"))
        recorded_total += total
        ledger_total = await wallet_ledger_total(wallet["_id"])
        if ledger_total != total:
            mismatches.append({
                "wallet_id": wallet["_id"],
                "wallet_total": str(total),
                "ledger_total": str(ledger_total),
                "difference": str(total - ledger_total),
            })
    return {
        "wallets_checked": checked,
        "total_alex_recorded": str(recorded_total),
        "balanced": not mismatches,
        "mismatches": mismatches,
    }
