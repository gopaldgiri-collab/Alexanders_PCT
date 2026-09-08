from fastapi import APIRouter, Depends, Header, Query, Request

from .. import config
from ..db import db
from ..deps import client_ip, get_onboarded_user
from ..errors import invalid_recipient, not_found
from ..models import TransferRequest, User
from ..security import rate_limit
from ..services import economy_service, ledger_service

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("")
async def my_wallet(user: User = Depends(get_onboarded_user)):
    """Read-only view of the server-authoritative wallet."""
    wallet = await economy_service.get_wallet(user.id)
    if not wallet:
        raise not_found("WALLET_NOT_FOUND", "Wallet not found.")
    return {**economy_service.wallet_view(wallet), "read_only": True, "limits": economy_service.limits()}


@router.get("/limits")
async def transfer_limits(_: User = Depends(get_onboarded_user)):
    return economy_service.limits()


@router.get("/recipient/{alexander_id}")
async def resolve_recipient(alexander_id: str, user: User = Depends(get_onboarded_user)):
    """Confirms a recipient exists before the player confirms a transfer."""
    identity = await db.alexander_identities.find_one({"alexander_id": alexander_id.strip()})
    if not identity:
        raise invalid_recipient()
    is_self = identity["user_id"] == user.id
    return {"alexander_id": identity["alexander_id"], "is_self": is_self}


@router.post("/transfer")
async def transfer(payload: TransferRequest, request: Request,
                   idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
                   user: User = Depends(get_onboarded_user)):
    """The only client-initiated balance-changing operation in Phase 2."""
    rate_limit(f"transfer:{user.id}", limit=20, window_seconds=60)
    key = payload.idempotency_key or idempotency_header
    transaction = await economy_service.transfer(
        user.id, payload.recipient_alexander_id, payload.amount,
        message=payload.message,
        idempotency_key=f"transfer:{user.id}:{key}" if key else None,
        ip=client_ip(request),
    )
    wallet = await economy_service.get_wallet(user.id)
    return {
        "transaction": ledger_service.transaction_view(transaction, user.id),
        "wallet": economy_service.wallet_view(wallet),
    }


@router.get("/transactions")
async def transactions(filter: str = Query("ALL"), cursor: str | None = Query(None),
                       limit: int = Query(config.TRANSACTION_PAGE_SIZE),
                       user: User = Depends(get_onboarded_user)):
    return await ledger_service.history(user.id, kind=filter.upper(), cursor=cursor, limit=limit)


@router.get("/transactions/{transaction_id}")
async def transaction_detail(transaction_id: str, user: User = Depends(get_onboarded_user)):
    view = await ledger_service.get_own_transaction(user.id, transaction_id)
    if not view:
        raise not_found("TRANSACTION_NOT_FOUND", "Transaction not found.")
    return view
