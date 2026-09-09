"""Marketplace: listings, orders and the atomic purchase workflow.

All ALEX movement is delegated to the Phase 2 economy service. This module never
writes to a wallet document. Ownership only changes through `purchase`.
"""
from ..db import db
from ..errors import (
    asset_not_available, asset_not_sellable, cannot_buy_own_asset, duplicate_transaction,
    insufficient_balance, listing_already_exists, listing_not_active, listing_not_found,
    listing_price_below_minimum, not_asset_owner,
)
from ..models import (
    Asset, AssetStatus, Listing, ListingStatus, Order, OrderStatus, utcnow_iso,
)
from pymongo.errors import DuplicateKeyError

from . import asset_service, audit_service, citizen_world_service, economy_service, ownership_service


def listing_view(listing: Listing) -> dict:
    return {
        "listing_id": listing.id,
        "asset_id": listing.asset_id,
        "asset_code": listing.asset_code,
        "price": listing.price,
        "minimum_price": listing.minimum_price,
        "currency": listing.currency,
        "status": listing.status,
        "seller_alexander_id": listing.seller_alexander_id,
        "created_at": listing.created_at,
        "expires_at": listing.expires_at,
    }


def order_view(order: Order) -> dict:
    return {
        "order_id": order.id,
        "listing_id": order.listing_id,
        "asset_id": order.asset_id,
        "asset_code": order.asset_code,
        "buyer_alexander_id": order.buyer_alexander_id,
        "seller_alexander_id": order.seller_alexander_id,
        "price": order.price,
        "currency": order.currency,
        "status": order.status,
        "purchase_transaction_id": order.purchase_transaction_id,
        "sale_transaction_id": order.sale_transaction_id,
        "ownership_id": order.ownership_id,
        "created_at": order.created_at,
        "completed_at": order.completed_at,
        "failure_reason": order.failure_reason,
    }


async def _require_listing(listing_id: str) -> Listing:
    listing = Listing.from_mongo(await db.listings.find_one({"_id": listing_id}))
    if not listing:
        raise listing_not_found()
    return listing


# ---------------------------------------------------------------------------
# Listing lifecycle
# ---------------------------------------------------------------------------

async def create_listing(seller_user_id: str, asset_id: str, price, *, expires_at=None,
                         ip: str | None = None) -> dict:
    asset = await asset_service.require_asset(asset_id)
    if asset.owner_user_id != seller_user_id:
        raise not_asset_owner()
    if asset.locked_by_order_id:
        raise asset_not_sellable("This asset is currently part of a purchase.")
    if asset.status not in asset_service.SELLABLE_STATUSES:
        raise asset_not_sellable(f"An asset with status {asset.status} cannot be listed.")

    value = economy_service.parse_amount(price)
    # The server always recalculates the minimum — client values are ignored.
    minimum = int(asset.minimum_resale_price)
    if value < minimum:
        raise listing_price_below_minimum(str(minimum))

    listing = Listing(
        asset_id=asset.id,
        asset_code=asset.asset_code,
        seller_user_id=seller_user_id,
        seller_alexander_id=await asset_service.owner_alexander_id(seller_user_id),
        price=str(value),
        minimum_price=str(minimum),
        expires_at=expires_at,
    )
    try:
        await db.listings.insert_one(listing.to_mongo())
    except DuplicateKeyError:
        raise listing_already_exists()

    await db.assets.update_one(
        {"_id": asset.id},
        {"$set": {"status": AssetStatus.LISTED.value, "current_value": str(value),
                  "updated_at": utcnow_iso()}},
    )
    await audit_service.record(
        "ASSET_LISTED", actor_user_id=seller_user_id,
        metadata={"asset_id": asset.id, "asset_code": asset.asset_code,
                  "listing_id": listing.id, "price": str(value)}, ip=ip,
    )
    return listing_view(listing)


async def update_listing_price(seller_user_id: str, listing_id: str, price, *, ip=None) -> dict:
    listing = await _require_listing(listing_id)
    if listing.seller_user_id != seller_user_id:
        raise not_asset_owner()
    if listing.status != ListingStatus.ACTIVE.value:
        raise listing_not_active()
    if listing.locked_by_order_id:
        raise asset_not_available()

    asset = await asset_service.require_asset(listing.asset_id)
    if asset.owner_user_id != seller_user_id:
        raise not_asset_owner()

    value = economy_service.parse_amount(price)
    minimum = int(asset.minimum_resale_price)
    if value < minimum:
        raise listing_price_below_minimum(str(minimum))

    now = utcnow_iso()
    result = await db.listings.update_one(
        {"_id": listing.id, "status": ListingStatus.ACTIVE.value, "locked_by_order_id": None},
        {"$set": {"price": str(value), "minimum_price": str(minimum), "updated_at": now}},
    )
    if result.modified_count != 1:
        raise asset_not_available()
    await db.assets.update_one(
        {"_id": asset.id}, {"$set": {"current_value": str(value), "updated_at": now}}
    )
    await audit_service.record(
        "ASSET_PRICE_CHANGED", actor_user_id=seller_user_id,
        metadata={"listing_id": listing.id, "asset_id": asset.id, "price": str(value)}, ip=ip,
    )
    return listing_view(await _require_listing(listing.id))


async def cancel_listing(seller_user_id: str, listing_id: str, *, ip=None) -> dict:
    listing = await _require_listing(listing_id)
    if listing.seller_user_id != seller_user_id:
        raise not_asset_owner()
    if listing.status != ListingStatus.ACTIVE.value:
        raise listing_not_active()
    if listing.locked_by_order_id:
        raise asset_not_available()

    asset = await asset_service.require_asset(listing.asset_id)
    if asset.owner_user_id != seller_user_id:
        raise not_asset_owner()

    now = utcnow_iso()
    result = await db.listings.update_one(
        {"_id": listing.id, "status": ListingStatus.ACTIVE.value, "locked_by_order_id": None},
        {"$set": {"status": ListingStatus.CANCELLED.value, "updated_at": now}},
    )
    if result.modified_count != 1:
        raise asset_not_available()
    await db.assets.update_one(
        {"_id": asset.id},
        {"$set": {"status": AssetStatus.AVAILABLE.value, "updated_at": now}},
    )
    await audit_service.record(
        "ASSET_LISTING_CANCELLED", actor_user_id=seller_user_id,
        metadata={"listing_id": listing.id, "asset_id": asset.id}, ip=ip,
    )
    return listing_view(await _require_listing(listing.id))


# ---------------------------------------------------------------------------
# Purchase
# ---------------------------------------------------------------------------

async def _release_locks(order_id: str, asset_id: str, listing_id: str):
    now = utcnow_iso()
    await db.listings.update_one(
        {"_id": listing_id, "locked_by_order_id": order_id},
        {"$set": {"locked_by_order_id": None, "updated_at": now}},
    )
    await db.assets.update_one(
        {"_id": asset_id, "locked_by_order_id": order_id},
        {"$set": {"locked_by_order_id": None, "status": AssetStatus.LISTED.value,
                  "updated_at": now}},
    )


async def _fail_order(order_id: str, reason: str):
    await db.orders.update_one(
        {"_id": order_id, "status": {"$in": [OrderStatus.PENDING.value, OrderStatus.PROCESSING.value]}},
        {"$set": {"status": OrderStatus.FAILED.value, "failure_reason": reason,
                  "updated_at": utcnow_iso()}},
    )


async def purchase(buyer_user_id: str, listing_id: str, *, idempotency_key: str | None = None,
                   ip: str | None = None) -> dict:
    # 1. Re-read the authoritative listing and asset — never trust client state.
    listing = await _require_listing(listing_id)
    if listing.status != ListingStatus.ACTIVE.value:
        raise listing_not_active()
    asset = await asset_service.require_asset(listing.asset_id)

    if listing.seller_user_id == buyer_user_id:
        raise cannot_buy_own_asset()
    # 2. The seller must still own the asset at purchase time.
    if asset.owner_user_id != listing.seller_user_id:
        raise asset_not_available()
    if asset.locked_by_order_id:
        raise asset_not_available()

    price = int(listing.price)
    wallet = await economy_service.require_active_wallet(buyer_user_id, owner=True)
    if int(wallet.available) < price:
        raise insufficient_balance()

    buyer_alexander_id = await asset_service.owner_alexander_id(buyer_user_id)
    key = f"order:{buyer_user_id}:{idempotency_key or listing.id}"

    order = Order(
        idempotency_key=key,
        listing_id=listing.id,
        asset_id=asset.id,
        asset_code=asset.asset_code,
        buyer_user_id=buyer_user_id,
        buyer_alexander_id=buyer_alexander_id,
        seller_user_id=listing.seller_user_id,
        seller_alexander_id=listing.seller_alexander_id or "ALEXANDER",
        price=str(price),
    )
    try:
        await db.orders.insert_one(order.to_mongo())
    except DuplicateKeyError:
        existing = Order.from_mongo(await db.orders.find_one({"idempotency_key": key}))
        if existing.status == OrderStatus.COMPLETED.value:
            return {
                "order": order_view(existing),
                "asset": await asset_service.public_view(
                    await asset_service.require_asset(existing.asset_id),
                    viewer_user_id=buyer_user_id),
            }
        if existing.status in (OrderStatus.PENDING.value, OrderStatus.PROCESSING.value):
            raise duplicate_transaction()
        raise asset_not_available()

    # 3. Claim the listing and the asset. Only one concurrent buyer can win.
    claimed_listing = await db.listings.update_one(
        {"_id": listing.id, "status": ListingStatus.ACTIVE.value, "locked_by_order_id": None},
        {"$set": {"locked_by_order_id": order.id, "updated_at": utcnow_iso()}},
    )
    if claimed_listing.modified_count != 1:
        await _fail_order(order.id, "Listing was claimed by another buyer")
        raise asset_not_available()

    claimed_asset = await db.assets.update_one(
        {"_id": asset.id, "locked_by_order_id": None, "status": AssetStatus.LISTED.value},
        {"$set": {"locked_by_order_id": order.id, "status": AssetStatus.LOCKED.value,
                  "updated_at": utcnow_iso()}},
    )
    if claimed_asset.modified_count != 1:
        await _release_locks(order.id, asset.id, listing.id)
        await _fail_order(order.id, "Asset was claimed by another buyer")
        raise asset_not_available()

    await db.orders.update_one(
        {"_id": order.id}, {"$set": {"status": OrderStatus.PROCESSING.value,
                                     "updated_at": utcnow_iso()}}
    )
    await audit_service.record(
        "ASSET_PURCHASE_INITIATED", actor_user_id=buyer_user_id,
        metadata={"order_id": order.id, "asset_id": asset.id, "price": str(price)}, ip=ip,
    )

    # 4. Settle ALEX through the Phase 2 economy service.
    try:
        purchase_tx, sale_tx = await economy_service.settle_order(
            order_id=order.id, buyer_user_id=buyer_user_id,
            seller_user_id=listing.seller_user_id, amount=price,
            buyer_alexander_id=buyer_alexander_id,
            seller_alexander_id=listing.seller_alexander_id,
            description=f"{asset.name} ({asset.asset_code})", ip=ip,
        )
    except Exception as exc:
        await _release_locks(order.id, asset.id, listing.id)
        await _fail_order(order.id, str(getattr(exc, "detail", exc)))
        raise

    # 5. Transfer ownership and re-price the asset under the 10% resale rule.
    try:
        ownership = await ownership_service.record_transfer(
            asset=asset, new_owner_user_id=buyer_user_id, price=str(price),
            transaction_id=purchase_tx.id, order_id=order.id, ip=ip,
        )
        now = utcnow_iso()
        await db.assets.update_one(
            {"_id": asset.id},
            {"$set": {
                "owner_user_id": buyer_user_id,
                "acquisition_price": str(price),
                "current_value": str(price),
                "minimum_resale_price": asset_service.minimum_resale_price(price),
                "status": AssetStatus.AVAILABLE.value,
                "locked_by_order_id": None,
                "updated_at": now,
            }, "$inc": {"transfer_count": 1}},
        )
        await db.listings.update_one(
            {"_id": listing.id},
            {"$set": {"status": ListingStatus.SOLD.value, "order_id": order.id,
                      "locked_by_order_id": None, "updated_at": now}},
        )
        await db.orders.update_one(
            {"_id": order.id},
            {"$set": {"status": OrderStatus.COMPLETED.value, "completed_at": now,
                      "purchase_transaction_id": purchase_tx.id,
                      "sale_transaction_id": sale_tx.id if sale_tx else None,
                      "ownership_id": ownership.id, "updated_at": now}},
        )
        # A seller who no longer owns the property cannot keep it as their home.
        if listing.seller_user_id:
            await citizen_world_service.clear_home_if_lost(listing.seller_user_id, asset.id)
    except Exception as exc:
        # Settlement already happened, so reverse it rather than leave a partial sale.
        await economy_service.reverse(
            purchase_tx.id, reason=f"Ownership transfer failed for order {order.id}",
            actor_user_id=buyer_user_id, ip=ip,
        )
        if sale_tx:
            await economy_service.reverse(
                sale_tx.id, reason=f"Ownership transfer failed for order {order.id}",
                actor_user_id=buyer_user_id, ip=ip,
            )
        await _release_locks(order.id, asset.id, listing.id)
        await _fail_order(order.id, str(getattr(exc, "detail", exc)))
        raise

    await audit_service.record(
        "ASSET_PURCHASE_COMPLETED", actor_user_id=buyer_user_id,
        target_user_id=listing.seller_user_id,
        metadata={"order_id": order.id, "asset_id": asset.id, "asset_code": asset.asset_code,
                  "price": str(price), "purchase_transaction_id": purchase_tx.id,
                  "sale_transaction_id": sale_tx.id if sale_tx else None}, ip=ip,
    )

    completed = Order.from_mongo(await db.orders.find_one({"_id": order.id}))
    updated_asset = await asset_service.require_asset(asset.id)
    # Phase 5 social side-effects only. Settlement is already final and these
    # can never affect the economy, ownership or the order outcome.
    await _record_social_acquisition(buyer_user_id, updated_asset)
    return {
        "order": order_view(completed),
        "asset": await asset_service.public_view(updated_asset, viewer_user_id=buyer_user_id),
        "wallet": economy_service.wallet_view(await economy_service.get_wallet(buyer_user_id)),
    }


async def _record_social_acquisition(buyer_user_id: str, asset):
    """Publishes a public-asset acquisition activity and refreshes badges."""
    try:
        from . import activity_service, badge_service
        visibility = "PUBLIC" if getattr(asset, "visibility", "PUBLIC") == "PUBLIC" else "PRIVATE"
        await activity_service.record(
            buyer_user_id, "ASSET_ACQUIRED",
            target_type="ASSET", target_id=asset.id,
            message=f"Acquired {asset.name}",
            visibility=visibility,
            metadata={"asset_code": asset.asset_code, "category": asset.category,
                      "city": (asset.location or {}).get("city")},
        )
        await badge_service.sync(buyer_user_id)
    except Exception:  # pragma: no cover - social must never break settlement
        pass


async def my_orders(user_id: str, limit: int = 50) -> dict:
    docs = await db.orders.find(
        {"$or": [{"buyer_user_id": user_id}, {"seller_user_id": user_id}]}
    ).sort("created_at", -1).to_list(limit)
    return {"orders": [order_view(Order.from_mongo(d)) for d in docs]}


async def my_listings(user_id: str, limit: int = 100) -> dict:
    docs = await db.listings.find({"seller_user_id": user_id}).sort("created_at", -1).to_list(limit)
    return {"listings": [listing_view(Listing.from_mongo(d)) for d in docs]}
