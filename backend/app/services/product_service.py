"""Digital products: the creator foundation.

Alexander stores product metadata, versions, pricing and entitlements. It never
executes citizen-supplied code — there is no sandbox, no shell and no runtime
here by design. Sales settle through the Phase 2 economy service only.
"""
import logging
import re

from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    invalid_request, product_already_owned, product_invalid_state, product_not_found,
)
from ..models import (
    DigitalProduct, DigitalProductOrder, NotificationType, TransactionType, utcnow_iso,
)
from ..security import rate_limit
from . import audit_service, career_service, economy_service

logger = logging.getLogger("alexander.products")


def limit(action: str, user_id: str):
    rule = config.WORK_RATE_LIMITS.get(action)
    if rule:
        rate_limit(f"product:{action}:{user_id}", limit=rule[0], window_seconds=rule[1])


def _clean(value: str | None, maximum: int) -> str | None:
    if value is None:
        return None
    cleaned = re.sub(r"<[^>]*>", "", value).strip()[:maximum]
    return cleaned or None


async def _alexander_id(user_id: str) -> str | None:
    doc = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    return doc.get("alexander_id") if doc else None


async def product_view(doc: dict, viewer_user_id: str | None = None) -> dict:
    owned = False
    if viewer_user_id:
        owned = bool(await db.digital_product_orders.find_one(
            {"product_id": doc["_id"], "buyer_user_id": viewer_user_id}, {"_id": 1}))
    is_creator = viewer_user_id == doc.get("creator_user_id")
    view = {
        "product_id": doc["_id"],
        "title": doc.get("title"),
        "description": doc.get("description"),
        "product_type": doc.get("product_type"),
        "price": doc.get("price"),
        "currency": doc.get("currency", config.CURRENCY_CODE),
        "status": doc.get("status"),
        "version": doc.get("version"),
        "creator_alexander_id": doc.get("creator_alexander_id"),
        "owner_type": doc.get("owner_type", "CITIZEN"),
        "business_id": doc.get("business_id"),
        "business_name": doc.get("business_name"),
        "seller_display": doc.get("seller_display") or doc.get("creator_alexander_id"),
        "skills": [career_service.skill_label(c) for c in (doc.get("skills") or [])],
        "sales_count": doc.get("sales_count", 0),
        "is_creator": is_creator,
        "owned": owned,
        "created_at": doc.get("created_at"),
        "published_at": doc.get("published_at"),
    }
    if is_creator:
        view["revenue"] = doc.get("revenue", "0")
    # Reference material is an entitlement: creators and owners only.
    if is_creator or owned:
        view["reference_url"] = (doc.get("metadata") or {}).get("reference_url")
    return view


async def create_product(creator_user_id: str, payload, ip: str | None = None) -> dict:
    product_type = (payload.product_type or "OTHER").upper()
    if product_type not in config.PRODUCT_TYPES:
        raise invalid_request("Choose a valid product type.")
    price = economy_service.parse_amount(payload.price or "0")
    if price < config.PRODUCT_MIN_PRICE_ALEX or price > config.PRODUCT_MAX_PRICE_ALEX:
        raise invalid_request(
            f"The price must be between {config.PRODUCT_MIN_PRICE_ALEX:,} and "
            f"{config.PRODUCT_MAX_PRICE_ALEX:,} ALEX."
        )
    business = None
    business_id = getattr(payload, "business_id", None)
    if business_id:
        from . import business_service
        if not config.FEATURE_FLAGS.get("BUSINESS_PRODUCTS_ENABLED"):
            raise invalid_request("Business products are not available right now.")
        business, _member = await business_service.require_permission(
            business_id, creator_user_id, "MANAGE_PRODUCTS")
        business_service.require_operating(business)

    product = DigitalProduct(
        creator_user_id=creator_user_id,
        creator_alexander_id=await _alexander_id(creator_user_id),
        title=_clean(payload.title, config.PRODUCT_TITLE_MAX_LENGTH),
        description=_clean(payload.description, config.PRODUCT_DESCRIPTION_MAX_LENGTH),
        product_type=product_type,
        price=str(price),
        currency=config.CURRENCY_CODE,
        status="DRAFT",
        version=_clean(payload.version, 16) or "1.0",
        skills=[s.upper() for s in (payload.skills or [])
                if s.upper() in career_service.SKILL_LOOKUP][:6],
        metadata={"reference_url": _clean(payload.reference_url, 500)},
    )
    if business:
        # The product belongs to the business; sales settle to its treasury
        # through the same economy. The authoring citizen keeps the credit.
        product.owner_type = "BUSINESS"
        product.business_id = business["_id"]
        product.business_name = business.get("name")
        product.seller_display = business.get("name")
        product.payee_account_id = business["_id"]
    else:
        product.payee_account_id = creator_user_id
        product.seller_display = product.creator_alexander_id
    await db.digital_products.insert_one(product.to_mongo())
    await audit_service.record(
        audit_service.PRODUCT_CREATED, actor_user_id=creator_user_id,
        metadata={"product_id": product.id, "product_type": product_type}, ip=ip,
    )
    return await product_view(await db.digital_products.find_one({"_id": product.id}),
                              creator_user_id)


async def update_product(creator_user_id: str, product_id: str, payload,
                         ip: str | None = None) -> dict:
    doc = await db.digital_products.find_one({"_id": product_id})
    if not doc:
        raise product_not_found()
    if doc["creator_user_id"] != creator_user_id:
        # Business products can also be managed by authorized business members.
        if not doc.get("business_id"):
            raise product_not_found()
        from . import business_service
        try:
            await business_service.require_permission(
                doc["business_id"], creator_user_id, "MANAGE_PRODUCTS")
        except Exception:
            raise product_not_found()
    if doc.get("status") == "SUSPENDED":
        raise product_invalid_state("This product is suspended.")

    updates: dict = {"updated_at": utcnow_iso()}
    if payload.title is not None:
        updates["title"] = _clean(payload.title, config.PRODUCT_TITLE_MAX_LENGTH)
    if payload.description is not None:
        updates["description"] = _clean(payload.description,
                                        config.PRODUCT_DESCRIPTION_MAX_LENGTH)
    if payload.version is not None:
        updates["version"] = _clean(payload.version, 16) or doc.get("version")
    if payload.price is not None:
        price = economy_service.parse_amount(payload.price)
        if price < config.PRODUCT_MIN_PRICE_ALEX or price > config.PRODUCT_MAX_PRICE_ALEX:
            raise invalid_request("Choose a valid product price.")
        updates["price"] = str(price)
    if payload.status is not None:
        status = payload.status.upper()
        if status not in ("DRAFT", "PUBLISHED", "UNPUBLISHED"):
            raise product_invalid_state("Choose a valid product status.")
        updates["status"] = status
        if status == "PUBLISHED" and not doc.get("published_at"):
            updates["published_at"] = utcnow_iso()

    await db.digital_products.update_one({"_id": product_id}, {"$set": updates})

    if updates.get("status") == "PUBLISHED" and doc.get("status") != "PUBLISHED":
        await career_service.ensure_career(creator_user_id)
        await db.career_profiles.update_one(
            {"user_id": creator_user_id}, {"$inc": {"products_published": 1}}
        )
        await career_service.add_xp(creator_user_id, config.PRODUCT_PUBLISH_XP,
                                    skill_codes=doc.get("skills") or [], reason="PRODUCT")
        await audit_service.record(
            audit_service.PRODUCT_PUBLISHED, actor_user_id=creator_user_id,
            metadata={"product_id": product_id}, ip=ip,
        )
        if doc.get("business_id"):
            from . import business_service
            await business_service.on_product_published(
                doc["business_id"], await db.digital_products.find_one({"_id": product_id}),
                creator_user_id,
            )
        try:
            from . import activity_service
            await activity_service.record(
                creator_user_id, "PRODUCT_PUBLISHED",
                message=f"Published a digital product: {updates.get('title') or doc.get('title')}",
                target_type="PRODUCT", target_id=product_id, visibility="PUBLIC",
            )
        except Exception:  # pragma: no cover
            pass
    else:
        await audit_service.record(
            audit_service.PRODUCT_UPDATED, actor_user_id=creator_user_id,
            metadata={"product_id": product_id}, ip=ip,
        )
    return await product_view(await db.digital_products.find_one({"_id": product_id}),
                              creator_user_id)


async def browse(viewer_user_id: str, *, q: str | None = None, product_type: str | None = None,
                 page: int = 1, page_size: int = config.PRODUCT_PAGE_SIZE) -> dict:
    page = max(1, page)
    page_size = max(1, min(page_size, 48))
    query: dict = {"status": "PUBLISHED", "visibility": "PUBLIC"}
    if q:
        pattern = {"$regex": re.escape(q.strip()[:60]), "$options": "i"}
        query["$or"] = [{"title": pattern}, {"description": pattern}]
    if product_type and product_type.upper() in config.PRODUCT_TYPES:
        query["product_type"] = product_type.upper()

    total = await db.digital_products.count_documents(query)
    docs = await db.digital_products.find(query).sort("published_at", -1) \
        .skip((page - 1) * page_size).limit(page_size).to_list(page_size)
    return {
        "items": [await product_view(d, viewer_user_id) for d in docs],
        "page": page, "page_size": page_size, "total": total,
        "has_more": (page - 1) * page_size + len(docs) < total,
        "product_types": config.PRODUCT_TYPES,
    }


async def get_product(product_id: str, viewer_user_id: str) -> dict:
    doc = await db.digital_products.find_one({"_id": product_id})
    if not doc:
        raise product_not_found()
    if doc.get("status") != "PUBLISHED" and doc["creator_user_id"] != viewer_user_id:
        allowed = False
        if doc.get("business_id"):
            from . import business_service
            member = await business_service.member_record(doc["business_id"], viewer_user_id)
            allowed = "MANAGE_PRODUCTS" in business_service.effective_permissions(member)
        if not allowed:
            raise product_not_found()
    return await product_view(doc, viewer_user_id)


async def my_creations(user_id: str) -> dict:
    docs = await db.digital_products.find({"creator_user_id": user_id}) \
        .sort("created_at", -1).to_list(100)
    orders = await db.digital_product_orders.find({"creator_user_id": user_id}) \
        .sort("created_at", -1).to_list(50)
    purchased = await db.digital_product_orders.find({"buyer_user_id": user_id}) \
        .sort("created_at", -1).to_list(50)
    library = []
    for order in purchased:
        product = await db.digital_products.find_one({"_id": order["product_id"]})
        if product:
            library.append(await product_view(product, user_id))
    career = await career_service.read_career(user_id)
    return {
        "products": [await product_view(d, user_id) for d in docs],
        "library": library,
        "sales": [
            {"order_id": o["_id"], "product_id": o["product_id"], "price": o.get("price"),
             "buyer_alexander_id": await _alexander_id(o["buyer_user_id"]),
             "created_at": o.get("created_at")}
            for o in orders
        ],
        "summary": {
            "products": len(docs),
            "published": len([d for d in docs if d.get("status") == "PUBLISHED"]),
            "sales": sum(d.get("sales_count", 0) for d in docs),
            "creator_earnings": career.creator_earnings,
        },
        "product_types": config.PRODUCT_TYPES,
        "price_limits": {"min": str(config.PRODUCT_MIN_PRICE_ALEX),
                         "max": str(config.PRODUCT_MAX_PRICE_ALEX)},
    }


async def purchase(buyer_user_id: str, product_id: str, ip: str | None = None) -> dict:
    """Buyer spends ALEX, creator receives ALEX — one economy, existing ledger."""
    doc = await db.digital_products.find_one({"_id": product_id})
    if not doc or doc.get("status") != "PUBLISHED":
        raise product_not_found()
    creator_user_id = doc["creator_user_id"]
    if creator_user_id == buyer_user_id:
        raise invalid_request("You already created this product.")
    # Sale proceeds go to the payee account: a business treasury for business
    # products, otherwise the creating citizen. One economy either way.
    payee_account_id = doc.get("payee_account_id") or creator_user_id
    owning_business_id = doc.get("business_id")
    if owning_business_id:
        from . import business_service
        member = await business_service.member_record(owning_business_id, buyer_user_id)
        if member and member.get("status") == "ACTIVE":
            raise invalid_request("Your business already owns this product.")
    if await db.digital_product_orders.find_one(
            {"product_id": product_id, "buyer_user_id": buyer_user_id}, {"_id": 1}):
        raise product_already_owned()

    price = economy_service.parse_amount(doc.get("price", "0"))
    order = DigitalProductOrder(
        product_id=product_id, buyer_user_id=buyer_user_id, creator_user_id=creator_user_id,
        price=str(price), currency=config.CURRENCY_CODE, status="PENDING",
        business_id=owning_business_id, payee_account_id=payee_account_id,
    )
    try:
        await db.digital_product_orders.insert_one(order.to_mongo())
    except DuplicateKeyError:
        raise product_already_owned()

    purchase_txn = sale_txn = None
    if price > 0:
        buyer_alexander_id = await _alexander_id(buyer_user_id)
        creator_alexander_id = doc.get("seller_display") or doc.get("creator_alexander_id")
        purchase_txn = await economy_service.debit(
            buyer_user_id, price,
            transaction_type=TransactionType.DIGITAL_PRODUCT_PURCHASE.value,
            idempotency_key=f"product:{order.id}:purchase",
            reference_type="DIGITAL_PRODUCT_ORDER", reference_id=order.id,
            description=f"Digital product: {doc.get('title')}",
            metadata={"counterparty": creator_alexander_id}, ip=ip,
        )
        try:
            sale_txn = await economy_service.credit(
                payee_account_id, price,
                transaction_type=TransactionType.DIGITAL_PRODUCT_SALE.value,
                idempotency_key=f"product:{order.id}:sale",
                reference_type="DIGITAL_PRODUCT_ORDER", reference_id=order.id,
                description=f"Digital product sale: {doc.get('title')}",
                metadata={"counterparty": buyer_alexander_id}, ip=ip,
            )
        except Exception:
            await economy_service.reverse(
                purchase_txn.id, reason=f"Product order {order.id} settlement failed",
                actor_user_id=buyer_user_id, ip=ip,
            )
            await db.digital_product_orders.delete_one({"_id": order.id})
            raise

    now = utcnow_iso()
    await db.digital_product_orders.update_one(
        {"_id": order.id},
        {"$set": {"status": "COMPLETED", "updated_at": now,
                  "purchase_transaction_id": purchase_txn.id if purchase_txn else None,
                  "sale_transaction_id": sale_txn.id if sale_txn else None}},
    )
    await db.digital_products.update_one(
        {"_id": product_id},
        {"$inc": {"sales_count": 1},
         "$set": {"revenue": str(int(doc.get("revenue") or 0) + price), "updated_at": now}},
    )
    if price > 0 and not owning_business_id:
        await career_service.record_earning(creator_user_id, price, creator=True)
    await career_service.sync_achievements(creator_user_id)
    if owning_business_id:
        from . import business_service, business_treasury_service
        from ..models import BusinessFinancialType
        if price > 0:
            await business_treasury_service.record_financial(
                owning_business_id,
                record_type=BusinessFinancialType.BUSINESS_PRODUCT_REVENUE.value,
                direction="IN", amount=price,
                transaction_id=sale_txn.id if sale_txn else None,
                counterparty_user_id=buyer_user_id,
                counterparty_alexander_id=await _alexander_id(buyer_user_id),
                reference_type="DIGITAL_PRODUCT_ORDER", reference_id=order.id,
                description=f"Product sale: {doc.get('title')}",
            )
        await business_service.on_product_sale(owning_business_id, doc, price, buyer_user_id)
    await audit_service.record(
        audit_service.PRODUCT_PURCHASED, actor_user_id=buyer_user_id,
        target_user_id=creator_user_id,
        metadata={"product_id": product_id, "order_id": order.id, "price": str(price)}, ip=ip,
    )
    try:
        from . import notification_service
        if owning_business_id:
            from . import business_service
            await business_service.notify_owners(
                owning_business_id, f"{doc.get('title')} was purchased.",
                event_key=f"PRODUCT_SALE:{order.id}", actor_user_id=buyer_user_id,
            )
        await notification_service.create(
            recipient_user_id=creator_user_id,
            notification_type=NotificationType.SYSTEM.value,
            actor_user_id=buyer_user_id, target_type="PRODUCT", target_id=product_id,
            message=f"Your product {doc.get('title')} was purchased.",
            event_key=f"PRODUCT_SALE:{order.id}",
        )
    except Exception:  # pragma: no cover
        pass
    return {"order_id": order.id, "product": await product_view(
        await db.digital_products.find_one({"_id": product_id}), buyer_user_id)}


async def public_products(creator_user_id: str, limit: int = 6) -> list[dict]:
    docs = await db.digital_products.find(
        {"creator_user_id": creator_user_id, "status": "PUBLISHED", "visibility": "PUBLIC"}
    ).sort("published_at", -1).to_list(limit)
    return [await product_view(d) for d in docs]
