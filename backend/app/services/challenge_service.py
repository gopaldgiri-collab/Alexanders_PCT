"""Daily, weekly and one-time challenges.

Every challenge is verified against real records before a reward is released,
and each claim is written once (unique index) with an idempotent economy key so
system-generated ALEX can never be minted twice or claimed by a client.
"""
import logging
from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import challenge_already_claimed, challenge_not_found, challenge_not_ready
from ..models import ChallengeCompletion, TransactionType, utcnow_iso
from . import audit_service, career_service, economy_service

logger = logging.getLogger("alexander.challenges")

CHALLENGE_LOOKUP = {c["code"]: c for c in config.CHALLENGES}


def period_key(period: str) -> str:
    now = datetime.now(timezone.utc)
    if period == "DAILY":
        return now.strftime("%Y-%m-%d")
    if period == "WEEKLY":
        return f"{now.isocalendar().year}-W{now.isocalendar().week:02d}"
    return "ONCE"


def _window_start(period: str) -> str | None:
    now = datetime.now(timezone.utc)
    if period == "DAILY":
        return now.strftime("%Y-%m-%dT00:00:00+00:00")
    if period == "WEEKLY":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return (start.strftime("%Y-%m-%dT00:00:00+00:00")
                if now.isocalendar().weekday == 1 else None)
    return None


async def _rule_met(user_id: str, challenge: dict) -> bool:
    rule = challenge["rule"]
    since = _window_start(challenge["period"])

    def scoped(query: dict, field: str = "created_at") -> dict:
        if since:
            query[field] = {"$gte": since}
        return query

    if rule == "WORK_APPROVED":
        return await db.work_orders.count_documents(scoped(
            {"worker_user_id": user_id, "status": "COMPLETED"}, "approved_at")) > 0
    if rule == "LEARNING_COMPLETED":
        return await db.learning_completions.count_documents(scoped({"user_id": user_id})) > 0
    if rule == "PRODUCT_PUBLISHED":
        return await db.digital_products.count_documents(
            {"creator_user_id": user_id, "status": "PUBLISHED"}) > 0
    if rule == "APPLICATION_CREATED":
        return await db.work_applications.count_documents({"worker_user_id": user_id}) > 0
    return False


async def list_challenges(user_id: str) -> dict:
    items = []
    for challenge in config.CHALLENGES:
        key = period_key(challenge["period"])
        claimed = await db.challenge_completions.find_one(
            {"user_id": user_id, "challenge_code": challenge["code"], "period_key": key},
            {"_id": 1},
        )
        items.append({
            "challenge_code": challenge["code"],
            "title": challenge["title"],
            "description": challenge["description"],
            "period": challenge["period"],
            "xp": challenge["xp"],
            "alex": str(min(challenge["alex"], config.CHALLENGE_MAX_ALEX_REWARD)),
            "claimed": bool(claimed),
            "ready": (not claimed) and await _rule_met(user_id, challenge),
        })
    return {"items": items, "disclaimer": config.WORK_DISCLAIMER}


async def claim(user_id: str, challenge_code: str, ip: str | None = None) -> dict:
    challenge = CHALLENGE_LOOKUP.get(challenge_code)
    if not challenge:
        raise challenge_not_found()
    if not await _rule_met(user_id, challenge):
        raise challenge_not_ready(f"{challenge['description']}")

    key = period_key(challenge["period"])
    alex = min(int(challenge["alex"]), config.CHALLENGE_MAX_ALEX_REWARD)
    completion = ChallengeCompletion(
        user_id=user_id, challenge_code=challenge_code, period_key=key,
        xp=int(challenge["xp"]), alex=str(alex),
    )
    try:
        await db.challenge_completions.insert_one(completion.to_mongo())
    except DuplicateKeyError:
        raise challenge_already_claimed()

    transaction = None
    if alex > 0:
        transaction = await economy_service.credit(
            user_id, alex,
            transaction_type=TransactionType.CHALLENGE_REWARD.value,
            idempotency_key=f"challenge:{user_id}:{challenge_code}:{key}",
            reference_type="CHALLENGE", reference_id=completion.id,
            description=f"Challenge reward: {challenge['title']}", ip=ip,
        )
        await db.challenge_completions.update_one(
            {"_id": completion.id},
            {"$set": {"reward_transaction_id": transaction.id, "updated_at": utcnow_iso()}},
        )
    progression = await career_service.add_xp(user_id, int(challenge["xp"]), reason="CHALLENGE")
    await audit_service.record(
        audit_service.CHALLENGE_CLAIMED, actor_user_id=user_id,
        metadata={"challenge_code": challenge_code, "period": key, "xp": challenge["xp"],
                  "alex": str(alex),
                  "transaction_id": transaction.id if transaction else None}, ip=ip,
    )
    return {"challenge_code": challenge_code, "xp": challenge["xp"], "alex": str(alex),
            "progression": progression}
