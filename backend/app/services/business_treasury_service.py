"""Phase 7 — business treasury, capital, payroll and the business finance view.

There is exactly one economy in Alexander. This module NEVER touches a balance
directly: every ALEX movement calls `economy_service` (debit / credit / lock /
unlock / reverse) and is therefore recorded in the existing immutable
double-entry ledger.

A business treasury is one row in the existing `wallets` collection whose
`user_id` is the business id and whose `account_type` is BUSINESS. It is created
without any allocation — a business can never receive the citizen 1,000,000 ALEX
founding grant, and the treasury is unreachable through the citizen wallet API.

`BusinessFinancialRecord` documents are accounting references only; the
authoritative money record is always the Phase 2 transaction and ledger entry.
"""
import logging

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    business_forbidden, business_invalid_state, business_payroll_empty,
    business_treasury_insufficient, invalid_request,
)
from ..models import (
    BusinessEventType, BusinessFinancialRecord, BusinessFinancialType, BusinessMemberStatus,
    TransactionType, Wallet, WalletStatus, new_id, utcnow_iso,
)
from . import audit_service, business_service, career_service, economy_service, social_service

logger = logging.getLogger("alexander.business.treasury")


# ---------------------------------------------------------------------------
# Treasury account (existing wallets collection, no allocation, no new engine)
# ---------------------------------------------------------------------------

async def ensure_treasury(business_id: str) -> dict:
    existing = await db.wallets.find_one(
        {"user_id": business_id, "currency": config.CURRENCY_CODE})
    if existing:
        return existing
    wallet = Wallet(
        user_id=business_id,
        currency=config.CURRENCY_CODE,
        available="0",
        locked="0",
        balance="0",
        status=WalletStatus.ACTIVE.value,
        initialized_at=utcnow_iso(),
    )
    document = wallet.to_mongo()
    # Distinguishes a business treasury from a citizen wallet everywhere,
    # including admin money-supply reporting.
    document["account_type"] = "BUSINESS"
    document["owner_ref"] = business_id
    try:
        await db.wallets.insert_one(document)
    except DuplicateKeyError:
        return await db.wallets.find_one(
            {"user_id": business_id, "currency": config.CURRENCY_CODE})
    await audit_service.record("BUSINESS_TREASURY_CREATED",
                               metadata={"business_id": business_id})
    return document


async def treasury_wallet(business_id: str) -> dict | None:
    return await db.wallets.find_one({"user_id": business_id, "currency": config.CURRENCY_CODE})


async def balances(business_id: str) -> dict:
    wallet = await treasury_wallet(business_id) or {}
    available = int(wallet.get("available", "0") or 0)
    locked = int(wallet.get("locked", "0") or 0)
    return {
        "available": str(available),
        "locked": str(locked),
        "total": str(available + locked),
        "currency": config.CURRENCY_CODE,
        "status": wallet.get("status", "ACTIVE"),
    }


async def available_amount(business_id: str) -> int:
    wallet = await treasury_wallet(business_id) or {}
    return int(wallet.get("available", "0") or 0)


# ---------------------------------------------------------------------------
# Business accounting records (references to existing economy transactions)
# ---------------------------------------------------------------------------

_MIRROR_FIELDS = {
    BusinessFinancialType.BUSINESS_CAPITAL.value: "capital_contributed",
    BusinessFinancialType.BUSINESS_REVENUE.value: "revenue_total",
    BusinessFinancialType.BUSINESS_PRODUCT_REVENUE.value: "revenue_total",
    BusinessFinancialType.BUSINESS_EXPENSE.value: "expense_total",
    BusinessFinancialType.BUSINESS_WORK_PAYMENT.value: "expense_total",
    BusinessFinancialType.BUSINESS_PAYROLL.value: "payroll_total",
    BusinessFinancialType.BUSINESS_DISTRIBUTION.value: "distribution_total",
    BusinessFinancialType.BUSINESS_REFUND.value: "expense_total",
}


async def record_financial(business_id: str, *, record_type: str, direction: str, amount: int,
                           transaction_id: str | None = None,
                           counterparty_user_id: str | None = None,
                           counterparty_alexander_id: str | None = None,
                           reference_type: str | None = None, reference_id: str | None = None,
                           description: str | None = None,
                           metadata: dict | None = None) -> dict | None:
    """Adds business context to a settled economy transaction (idempotently)."""
    record = BusinessFinancialRecord(
        business_id=business_id,
        record_type=record_type,
        direction=direction,
        amount=str(int(amount)),
        currency=config.CURRENCY_CODE,
        counterparty_user_id=counterparty_user_id,
        counterparty_alexander_id=counterparty_alexander_id,
        transaction_id=transaction_id,
        reference_type=reference_type,
        reference_id=reference_id,
        description=description,
        metadata=metadata or {},
    )
    try:
        await db.business_financial_records.insert_one(record.to_mongo())
    except DuplicateKeyError:
        return None  # this transaction has already been mirrored

    field = _MIRROR_FIELDS.get(record_type)
    if field:
        business = await db.businesses.find_one({"_id": business_id}, {field: 1})
        current = int((business or {}).get(field, "0") or 0)
        await db.businesses.update_one(
            {"_id": business_id},
            {"$set": {field: str(current + int(amount)), "updated_at": utcnow_iso()}},
        )
    if record_type in (BusinessFinancialType.BUSINESS_REVENUE.value,
                       BusinessFinancialType.BUSINESS_PRODUCT_REVENUE.value):
        await business_service.register_revenue_xp(business_id, int(amount))
    return record.to_mongo()


# ---------------------------------------------------------------------------
# Capital, distributions and expenses
# ---------------------------------------------------------------------------

async def _require_owner(business_id: str, user_id: str) -> tuple[dict, dict]:
    business, member = await business_service.require_permission(business_id, user_id)
    if not business_service.is_owner_role(member.get("role", "")):
        raise business_forbidden("Only business owners can do this.")
    return business, member


async def contribute_capital(business_id: str, user_id: str, amount, *,
                             note: str | None = None, client_reference: str | None = None,
                             ip: str | None = None) -> dict:
    """Founder/owner funds the business from their personal ALEX wallet."""
    if not config.FEATURE_FLAGS.get("BUSINESS_TREASURY_ENABLED"):
        raise business_invalid_state("Business finance is not available right now.")
    business_service.limit("BUSINESS_FINANCE", user_id)
    business, _member = await _require_owner(business_id, user_id)
    if business.get("status") == "CLOSED":
        raise business_invalid_state("A closed business cannot receive capital.")

    value = economy_service.parse_amount(amount)
    if value < config.BUSINESS_MIN_CAPITAL_ALEX or value > config.BUSINESS_MAX_CAPITAL_ALEX:
        raise invalid_request(
            f"Capital must be between {config.BUSINESS_MIN_CAPITAL_ALEX:,} and "
            f"{config.BUSINESS_MAX_CAPITAL_ALEX:,} ALEX."
        )
    await ensure_treasury(business_id)
    operation = client_reference or new_id()
    alexander_id = await business_service.alexander_id_of(user_id)

    # Money leaves the citizen wallet and enters the treasury — one economy,
    # two idempotent legs, with compensation if the second leg fails.
    debit = await economy_service.debit(
        user_id, value, transaction_type=TransactionType.DEBIT.value,
        idempotency_key=f"business:{business_id}:capital:{operation}:out",
        reference_type=BusinessFinancialType.BUSINESS_CAPITAL.value, reference_id=business_id,
        description=f"Capital into {business.get('name')}",
        metadata={"business_id": business_id, "business_code": business.get("business_code"),
                  "note": note}, ip=ip,
    )
    try:
        credit = await economy_service.credit(
            business_id, value, transaction_type=TransactionType.CREDIT.value,
            idempotency_key=f"business:{business_id}:capital:{operation}:in",
            reference_type=BusinessFinancialType.BUSINESS_CAPITAL.value,
            reference_id=business_id,
            description=f"Founding capital from {alexander_id}",
            metadata={"business_id": business_id, "counterparty": alexander_id}, ip=ip,
        )
    except Exception:
        await economy_service.reverse(
            debit.id, reason=f"Business capital into {business_id} failed",
            actor_user_id=user_id, ip=ip,
        )
        raise

    await record_financial(
        business_id, record_type=BusinessFinancialType.BUSINESS_CAPITAL.value, direction="IN",
        amount=value, transaction_id=credit.id, counterparty_user_id=user_id,
        counterparty_alexander_id=alexander_id, reference_type="BUSINESS_CAPITAL",
        reference_id=business_id, description=note or "Capital contribution",
    )
    await business_service.add_xp(business_id, config.BUSINESS_XP["CAPITAL_CONTRIBUTED"],
                                  reason="CAPITAL")
    await business_service.record_event(
        business_id, BusinessEventType.CAPITAL_CONTRIBUTED.value, actor_user_id=user_id,
        message=f"{value:,} ALEX of capital contributed",
        metadata={"amount": str(value), "transaction_id": credit.id},
    )
    await audit_service.record("BUSINESS_CAPITAL_CONTRIBUTED", actor_user_id=user_id,
                               metadata={"business_id": business_id, "amount": str(value),
                                         "transaction_id": credit.id}, ip=ip)
    await business_service.refresh_metrics(business_id)
    return {"amount": str(value), "transaction_id": credit.id,
            "treasury": await balances(business_id)}


async def distribute(business_id: str, user_id: str, payload, ip: str | None = None) -> dict:
    """Pays business funds to an owner. Fictional mechanics, never a dividend."""
    if not config.FEATURE_FLAGS.get("BUSINESS_TREASURY_ENABLED"):
        raise business_invalid_state("Business finance is not available right now.")
    business_service.limit("BUSINESS_FINANCE", user_id)
    business, _member = await business_service.require_permission(
        business_id, user_id, "SPEND_TREASURY")

    recipient_user_id = user_id
    if payload.alexander_id:
        identity = await social_service.resolve_citizen(payload.alexander_id)
        recipient_user_id = identity["user_id"]
    recipient = await db.business_members.find_one(
        {"business_id": business_id, "user_id": recipient_user_id,
         "status": BusinessMemberStatus.ACTIVE.value})
    if not recipient or not business_service.is_owner_role(recipient.get("role", "")):
        raise business_forbidden("Distributions can only be paid to a business owner.")

    value = economy_service.parse_amount(payload.amount)
    if value > await available_amount(business_id):
        raise business_treasury_insufficient()
    operation = payload.client_reference or new_id()
    alexander_id = await business_service.alexander_id_of(recipient_user_id)

    debit = await economy_service.debit(
        business_id, value, transaction_type=TransactionType.DEBIT.value,
        idempotency_key=f"business:{business_id}:distribution:{operation}:out",
        reference_type=BusinessFinancialType.BUSINESS_DISTRIBUTION.value,
        reference_id=business_id,
        description=f"Owner distribution to {alexander_id}",
        metadata={"business_id": business_id, "counterparty": alexander_id}, ip=ip,
    )
    try:
        credit = await economy_service.credit(
            recipient_user_id, value, transaction_type=TransactionType.CREDIT.value,
            idempotency_key=f"business:{business_id}:distribution:{operation}:in",
            reference_type=BusinessFinancialType.BUSINESS_DISTRIBUTION.value,
            reference_id=business_id,
            description=f"Distribution from {business.get('name')}",
            metadata={"business_id": business_id,
                      "business_code": business.get("business_code")}, ip=ip,
        )
    except Exception:
        await economy_service.reverse(
            debit.id, reason=f"Business distribution from {business_id} failed",
            actor_user_id=user_id, ip=ip,
        )
        raise

    await record_financial(
        business_id, record_type=BusinessFinancialType.BUSINESS_DISTRIBUTION.value,
        direction="OUT", amount=value, transaction_id=debit.id,
        counterparty_user_id=recipient_user_id, counterparty_alexander_id=alexander_id,
        reference_type="BUSINESS_DISTRIBUTION", reference_id=business_id,
        description=payload.note or "Owner distribution",
    )
    await business_service.record_event(
        business_id, BusinessEventType.DISTRIBUTION_PAID.value, actor_user_id=user_id,
        target_user_id=recipient_user_id, message=f"{value:,} ALEX distributed",
        metadata={"amount": str(value), "transaction_id": debit.id},
    )
    await audit_service.record("BUSINESS_DISTRIBUTION", actor_user_id=user_id,
                               target_user_id=recipient_user_id,
                               metadata={"business_id": business_id, "amount": str(value),
                                         "transaction_id": debit.id}, ip=ip)
    await business_service.notify(
        recipient_user_id, f"{business.get('name')} distributed {value:,} ALEX to you.",
        event_key=f"BUSINESS_DISTRIBUTION:{credit.id}", business_id=business_id,
        actor_user_id=user_id,
    )
    return {"amount": str(value), "transaction_id": debit.id,
            "treasury": await balances(business_id)}


async def expense(business_id: str, user_id: str, payload, ip: str | None = None) -> dict:
    """Records a fictional operating expense out of the treasury."""
    if not config.FEATURE_FLAGS.get("BUSINESS_TREASURY_ENABLED"):
        raise business_invalid_state("Business finance is not available right now.")
    business_service.limit("BUSINESS_FINANCE", user_id)
    business, _member = await business_service.require_permission(
        business_id, user_id, "SPEND_TREASURY")
    business_service.require_operating(business)

    value = economy_service.parse_amount(payload.amount)
    if value > await available_amount(business_id):
        raise business_treasury_insufficient()
    operation = payload.client_reference or new_id()
    category = (payload.category or "OPERATIONS").upper()[:40]

    transaction = await economy_service.debit(
        business_id, value, transaction_type=TransactionType.DEBIT.value,
        idempotency_key=f"business:{business_id}:expense:{operation}",
        reference_type=BusinessFinancialType.BUSINESS_EXPENSE.value, reference_id=business_id,
        description=f"Business expense: {category}",
        metadata={"business_id": business_id, "category": category,
                  "note": payload.note}, ip=ip,
    )
    await record_financial(
        business_id, record_type=BusinessFinancialType.BUSINESS_EXPENSE.value, direction="OUT",
        amount=value, transaction_id=transaction.id, reference_type="BUSINESS_EXPENSE",
        reference_id=business_id, description=payload.note or category,
        metadata={"category": category},
    )
    await business_service.record_event(
        business_id, BusinessEventType.EXPENSE_RECORDED.value, actor_user_id=user_id,
        message=f"{value:,} ALEX expense ({category})",
        metadata={"amount": str(value), "category": category,
                  "transaction_id": transaction.id},
    )
    await audit_service.record("BUSINESS_EXPENSE", actor_user_id=user_id,
                               metadata={"business_id": business_id, "amount": str(value),
                                         "category": category,
                                         "transaction_id": transaction.id}, ip=ip)
    return {"amount": str(value), "transaction_id": transaction.id,
            "treasury": await balances(business_id)}


async def settle_residual(business_id: str, founder_user_id: str, ip: str | None = None):
    """On closure, residual treasury returns to the founder via the economy."""
    wallet = await treasury_wallet(business_id)
    if not wallet:
        return
    if int(wallet.get("locked", "0") or 0) > 0:
        from ..errors import business_has_open_escrow
        raise business_has_open_escrow()
    available = int(wallet.get("available", "0") or 0)
    if available <= 0:
        return
    operation = f"closure:{business_id}"
    debit = await economy_service.debit(
        business_id, available, transaction_type=TransactionType.DEBIT.value,
        idempotency_key=f"business:{business_id}:closure:out",
        reference_type=BusinessFinancialType.BUSINESS_DISTRIBUTION.value,
        reference_id=business_id, description="Closure settlement",
        metadata={"business_id": business_id, "operation": operation}, ip=ip,
    )
    try:
        await economy_service.credit(
            founder_user_id, available, transaction_type=TransactionType.CREDIT.value,
            idempotency_key=f"business:{business_id}:closure:in",
            reference_type=BusinessFinancialType.BUSINESS_DISTRIBUTION.value,
            reference_id=business_id, description="Business closure settlement",
            metadata={"business_id": business_id}, ip=ip,
        )
    except Exception:
        await economy_service.reverse(
            debit.id, reason=f"Business closure settlement {business_id} failed",
            actor_user_id=founder_user_id, ip=ip,
        )
        raise
    await record_financial(
        business_id, record_type=BusinessFinancialType.BUSINESS_DISTRIBUTION.value,
        direction="OUT", amount=available, transaction_id=debit.id,
        counterparty_user_id=founder_user_id, reference_type="BUSINESS_CLOSURE",
        reference_id=business_id, description="Closure settlement",
    )
    await audit_service.record("BUSINESS_CLOSURE_SETTLEMENT", actor_user_id=founder_user_id,
                               metadata={"business_id": business_id,
                                         "amount": str(available)}, ip=ip)


# ---------------------------------------------------------------------------
# Payroll — orchestration over the existing economy (never a second system)
# ---------------------------------------------------------------------------

async def _payroll_members(business_id: str, member_ids: list[str] | None = None) -> list[dict]:
    query: dict = {"business_id": business_id, "status": BusinessMemberStatus.ACTIVE.value}
    if member_ids:
        query["_id"] = {"$in": member_ids}
    docs = await db.business_members.find(query).to_list(config.BUSINESS_MAX_MEMBERS)
    return [d for d in docs if int(d.get("salary", "0") or 0) > 0]


async def payroll_preview(business_id: str, user_id: str,
                          member_ids: list[str] | None = None) -> dict:
    await business_service.require_permission(business_id, user_id, "RUN_PAYROLL")
    members = await _payroll_members(business_id, member_ids)
    total = sum(int(m.get("salary", "0") or 0) for m in members)
    available = await available_amount(business_id)
    return {
        "members": [
            {"member_id": m["_id"], "alexander_id": m.get("alexander_id"),
             "role": m.get("role"), "title": m.get("title"),
             "salary": m.get("salary", "0")}
            for m in members
        ],
        "member_count": len(members),
        "total_amount": str(total),
        "treasury_available": str(available),
        "sufficient": available >= total,
    }


async def run_payroll(business_id: str, user_id: str, payload, ip: str | None = None) -> dict:
    """Pays each team member through `economy_service`, idempotently per member."""
    if not config.FEATURE_FLAGS.get("BUSINESS_PAYROLL_ENABLED"):
        raise business_invalid_state("Payroll is not available right now.")
    business_service.limit("BUSINESS_FINANCE", user_id)
    business, _member = await business_service.require_permission(
        business_id, user_id, "RUN_PAYROLL")
    business_service.require_operating(business)

    members = await _payroll_members(business_id, payload.member_ids or None)
    if not members:
        raise business_payroll_empty()
    total = sum(int(m.get("salary", "0") or 0) for m in members)

    from ..models import BusinessPayrollRun
    run = BusinessPayrollRun(
        business_id=business_id, actor_user_id=user_id, status="PENDING",
        period_key=(payload.client_reference or utcnow_iso()[:10]),
        member_count=len(members), total_amount=str(total),
    )
    await db.business_payroll_runs.insert_one(run.to_mongo())

    paid_amount = 0
    results: list[dict] = []
    for member in members:
        salary = int(member.get("salary", "0") or 0)
        if salary > config.BUSINESS_MAX_SALARY_ALEX:
            results.append({"member_id": member["_id"], "status": "SKIPPED",
                            "reason": "SALARY_ABOVE_LIMIT", "amount": str(salary)})
            continue
        if salary > await available_amount(business_id):
            results.append({"member_id": member["_id"], "status": "UNPAID",
                            "reason": "INSUFFICIENT_TREASURY", "amount": str(salary)})
            continue
        try:
            debit = await economy_service.debit(
                business_id, salary, transaction_type=TransactionType.SALARY.value,
                idempotency_key=f"payroll:{run.id}:{member['_id']}:out",
                reference_type=BusinessFinancialType.BUSINESS_PAYROLL.value,
                reference_id=run.id, description=f"Payroll: {business.get('name')}",
                metadata={"business_id": business_id, "member_id": member["_id"],
                          "counterparty": member.get("alexander_id")}, ip=ip,
            )
            credit = await economy_service.credit(
                member["user_id"], salary, transaction_type=TransactionType.SALARY.value,
                idempotency_key=f"payroll:{run.id}:{member['_id']}:in",
                reference_type=BusinessFinancialType.BUSINESS_PAYROLL.value,
                reference_id=run.id, description=f"Salary from {business.get('name')}",
                metadata={"business_id": business_id,
                          "business_code": business.get("business_code")}, ip=ip,
            )
        except Exception as exc:  # one member failing must not break the run
            logger.warning("Payroll leg failed for member %s: %s", member["_id"], exc)
            results.append({"member_id": member["_id"], "status": "FAILED",
                            "reason": "SETTLEMENT_FAILED", "amount": str(salary)})
            continue

        paid_amount += salary
        results.append({"member_id": member["_id"], "status": "PAID", "amount": str(salary),
                        "alexander_id": member.get("alexander_id"),
                        "transaction_id": credit.id})
        await record_financial(
            business_id, record_type=BusinessFinancialType.BUSINESS_PAYROLL.value,
            direction="OUT", amount=salary, transaction_id=debit.id,
            counterparty_user_id=member["user_id"],
            counterparty_alexander_id=member.get("alexander_id"),
            reference_type="BUSINESS_PAYROLL", reference_id=run.id,
            description=f"Payroll to {member.get('alexander_id')}",
        )
        await db.business_members.update_one(
            {"_id": member["_id"]},
            {"$set": {"total_paid": str(int(member.get("total_paid", "0") or 0) + salary),
                      "updated_at": utcnow_iso()}},
        )
        # Salary counts as citizen earnings in the existing career system.
        await career_service.ensure_career(member["user_id"])
        await career_service.record_earning(member["user_id"], salary)
        await business_service.notify(
            member["user_id"],
            f"{business.get('name')} paid you {salary:,} ALEX.",
            event_key=f"BUSINESS_PAYROLL:{run.id}:{member['_id']}", business_id=business_id,
            actor_user_id=user_id,
        )

    paid_count = len([r for r in results if r["status"] == "PAID"])
    status = "COMPLETED" if paid_count == len(members) else (
        "PARTIAL" if paid_count else "FAILED")
    now = utcnow_iso()
    await db.business_payroll_runs.update_one(
        {"_id": run.id},
        {"$set": {"status": status, "paid_count": paid_count, "paid_amount": str(paid_amount),
                  "results": results, "completed_at": now, "updated_at": now}},
    )
    await business_service.record_event(
        business_id, BusinessEventType.PAYROLL_PROCESSED.value, actor_user_id=user_id,
        message=f"Payroll processed: {paid_amount:,} ALEX to {paid_count} citizen(s)",
        metadata={"run_id": run.id, "status": status, "paid_amount": str(paid_amount)},
    )
    await audit_service.record("BUSINESS_PAYROLL_PROCESSED", actor_user_id=user_id,
                               metadata={"business_id": business_id, "run_id": run.id,
                                         "status": status,
                                         "paid_amount": str(paid_amount)}, ip=ip)
    if paid_count:
        await business_service.add_xp(business_id, config.BUSINESS_XP["PAYROLL_RUN"],
                                      reason="PAYROLL")
    await business_service.refresh_metrics(business_id)
    return {
        "run_id": run.id,
        "status": status,
        "member_count": len(members),
        "paid_count": paid_count,
        "total_amount": str(total),
        "paid_amount": str(paid_amount),
        "results": results,
        "treasury": await balances(business_id),
    }


async def payroll_history(business_id: str, user_id: str, limit_count: int = 20) -> dict:
    await business_service.require_permission(business_id, user_id, "VIEW_FINANCE")
    docs = await db.business_payroll_runs.find(
        {"business_id": business_id}).sort("created_at", -1).to_list(limit_count)
    return {"items": [
        {"run_id": d["_id"], "status": d.get("status"), "member_count": d.get("member_count"),
         "paid_count": d.get("paid_count"), "total_amount": d.get("total_amount"),
         "paid_amount": d.get("paid_amount"), "created_at": d.get("created_at"),
         "completed_at": d.get("completed_at")}
        for d in docs
    ]}


# ---------------------------------------------------------------------------
# Finance views
# ---------------------------------------------------------------------------

async def finance_summary(business_id: str) -> dict:
    business = await db.businesses.find_one(
        {"_id": business_id},
        {"capital_contributed": 1, "revenue_total": 1, "expense_total": 1, "payroll_total": 1,
         "distribution_total": 1},
    ) or {}
    revenue = int(business.get("revenue_total", "0") or 0)
    expense = int(business.get("expense_total", "0") or 0)
    payroll = int(business.get("payroll_total", "0") or 0)
    return {
        # Business accounting information (mirrors of settled transactions).
        "capital_contributed": business.get("capital_contributed", "0"),
        "revenue_total": business.get("revenue_total", "0"),
        "expense_total": business.get("expense_total", "0"),
        "payroll_total": business.get("payroll_total", "0"),
        "distribution_total": business.get("distribution_total", "0"),
        "net_activity": str(revenue - expense - payroll),
        # Actual ALEX held in the existing economy — deliberately separate.
        "treasury": await balances(business_id),
        "note": "Business accounting figures are separate from the ALEX wallet balance.",
    }


async def finance_view(business_id: str, user_id: str, *, limit_count: int = 40) -> dict:
    from . import ledger_service
    await business_service.require_permission(business_id, user_id, "VIEW_FINANCE")
    records = await db.business_financial_records.find(
        {"business_id": business_id}).sort("created_at", -1).to_list(limit_count)
    # Authoritative money history comes from the existing ledger service, read
    # with the treasury account id.
    history = await ledger_service.history(business_id, kind="ALL", limit=limit_count)
    return {
        "summary": await finance_summary(business_id),
        "records": [
            {"record_id": r["_id"], "record_type": r.get("record_type"),
             "direction": r.get("direction"), "amount": r.get("amount"),
             "counterparty_alexander_id": r.get("counterparty_alexander_id"),
             "description": r.get("description"), "transaction_id": r.get("transaction_id"),
             "created_at": r.get("created_at")}
            for r in records
        ],
        "transactions": history.get("items", []),
        "payroll": (await payroll_history(business_id, user_id)).get("items", []),
        "disclaimer": config.BUSINESS_DISCLAIMER,
    }
