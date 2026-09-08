"""Ownership records and history. Ownership only changes through authorized workflows."""
from ..db import db
from ..models import Ownership, OwnershipStatus, utcnow_iso
from . import asset_service, audit_service


async def current_ownership(asset_id: str) -> Ownership | None:
    return Ownership.from_mongo(await db.ownerships.find_one(
        {"asset_id": asset_id, "status": OwnershipStatus.ACTIVE.value}
    ))


async def history(asset_id: str) -> list[dict]:
    docs = await db.ownerships.find({"asset_id": asset_id}).sort("transfer_number", 1).to_list(500)
    return [
        {
            "ownership_id": d["_id"],
            "transfer_number": d["transfer_number"],
            "owner_alexander_id": d.get("owner_alexander_id"),
            "previous_owner_alexander_id": d.get("previous_owner_alexander_id"),
            "acquisition_price": d["acquisition_price"],
            "acquisition_type": d.get("acquisition_type"),
            "acquisition_transaction_id": d.get("acquisition_transaction_id"),
            "order_id": d.get("order_id"),
            "status": d["status"],
            "started_at": d.get("started_at"),
            "ended_at": d.get("ended_at"),
        }
        for d in docs
    ]


async def record_transfer(*, asset, new_owner_user_id: str, price: str,
                          transaction_id: str | None, order_id: str | None,
                          acquisition_type: str = "MARKETPLACE_PURCHASE",
                          ip: str | None = None) -> Ownership:
    """Ends the previous ownership period and opens the new one. Internal use only."""
    previous = await current_ownership(asset.id)
    now = utcnow_iso()
    if previous:
        await db.ownerships.update_one(
            {"_id": previous.id},
            {"$set": {"status": OwnershipStatus.ENDED.value, "ended_at": now, "updated_at": now}},
        )

    ownership = Ownership(
        asset_id=asset.id,
        asset_code=asset.asset_code,
        owner_user_id=new_owner_user_id,
        owner_alexander_id=await asset_service.owner_alexander_id(new_owner_user_id),
        previous_owner_user_id=previous.owner_user_id if previous else None,
        previous_owner_alexander_id=previous.owner_alexander_id if previous else None,
        transfer_number=(previous.transfer_number + 1) if previous else 1,
        acquisition_price=str(price),
        acquisition_transaction_id=transaction_id,
        order_id=order_id,
        acquisition_type=acquisition_type,
        started_at=now,
    )
    await db.ownerships.insert_one(ownership.to_mongo())
    await audit_service.record(
        "ASSET_OWNERSHIP_CHANGED", actor_user_id=new_owner_user_id,
        metadata={"asset_id": asset.id, "asset_code": asset.asset_code,
                  "price": str(price), "order_id": order_id,
                  "transfer_number": ownership.transfer_number}, ip=ip,
    )
    return ownership
