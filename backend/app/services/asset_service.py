"""Universal Asset Engine — identification, valuation and discovery.

The 10% Alexander resale rule lives here and nowhere else. It is always
calculated from the PREVIOUS COMPLETED ACQUISITION PRICE, server-side.
"""
from .. import config
from ..db import db
from ..errors import asset_not_found, invalid_asset_definition
from ..models import Asset, AssetStatus, AssetVisibility

SELLABLE_STATUSES = {AssetStatus.AVAILABLE.value, AssetStatus.UNLISTED.value}


def minimum_resale_price(reference_price) -> str:
    """ceil(reference_price * 11 / 10) — never below the required 10% increase."""
    price = int(reference_price)
    numerator = price * config.RESALE_MULTIPLIER_NUMERATOR
    denominator = config.RESALE_MULTIPLIER_DENOMINATOR
    return str(-(-numerator // denominator))


def validate_definition(category: str, asset_type: str):
    definition = config.ASSET_CATEGORIES.get(category)
    if not definition:
        raise invalid_asset_definition(f"Unknown asset category: {category}")
    if not definition["types"]:
        raise invalid_asset_definition(f"The {category} category is not open yet.")
    if asset_type not in definition["types"]:
        raise invalid_asset_definition(f"{asset_type} is not a valid {category} type.")
    return definition


async def next_asset_code(category: str) -> str:
    definition = config.ASSET_CATEGORIES[category]
    counter = await db.counters.find_one_and_update(
        {"name": f"asset:{category}"}, {"$inc": {"value": 1}},
        upsert=True, return_document=True,
    )
    return f"{config.ASSET_CODE_PREFIX}-{definition['code']}-{counter['value']:06d}"


async def create_asset(*, category: str, asset_type: str, name: str, base_value,
                       description: str | None = None, location_id: str | None = None,
                       location: dict | None = None, media: dict | None = None,
                       metadata: dict | None = None, seed_key: str | None = None,
                       visibility: str = AssetVisibility.PUBLIC.value) -> Asset:
    validate_definition(category, asset_type)
    base = str(int(base_value))
    asset = Asset(
        asset_code=await next_asset_code(category),
        category=category,
        asset_type=asset_type,
        name=name,
        description=description,
        location_id=location_id,
        location=location or {},
        base_value=base,
        current_value=base,
        acquisition_price=None,
        # Never sold yet: the base value is the reference for the first sale.
        minimum_resale_price=base,
        status=AssetStatus.AVAILABLE.value,
        visibility=visibility,
        media=media or {},
        metadata=metadata or {},
        seed_key=seed_key,
    )
    await db.assets.insert_one(asset.to_mongo())
    return asset


async def get_asset(asset_id: str) -> Asset | None:
    doc = await db.assets.find_one({"$or": [{"_id": asset_id}, {"asset_code": asset_id}]})
    return Asset.from_mongo(doc)


async def require_asset(asset_id: str) -> Asset:
    asset = await get_asset(asset_id)
    if not asset:
        raise asset_not_found()
    return asset


async def owner_alexander_id(user_id: str | None) -> str | None:
    if not user_id:
        return None
    identity = await db.alexander_identities.find_one({"user_id": user_id}, {"alexander_id": 1})
    return identity.get("alexander_id") if identity else None


async def public_view(asset: Asset, *, viewer_user_id: str | None = None,
                      listing: dict | None = None) -> dict:
    owned_by_viewer = bool(viewer_user_id) and asset.owner_user_id == viewer_user_id
    view = {
        "asset_id": asset.id,
        "asset_code": asset.asset_code,
        "category": asset.category,
        "asset_type": asset.asset_type,
        "name": asset.name,
        "description": asset.description,
        "location": asset.location,
        "base_value": asset.base_value,
        "current_value": asset.current_value,
        "minimum_resale_price": asset.minimum_resale_price,
        "status": asset.status,
        "visibility": asset.visibility,
        "media": asset.media,
        "metadata": asset.metadata,
        "transfer_count": asset.transfer_count,
        "owner_alexander_id": await owner_alexander_id(asset.owner_user_id),
        "is_primary_market": asset.owner_user_id is None,
        "owned_by_viewer": owned_by_viewer,
        "created_at": asset.created_at,
        "disclaimer": config.ASSET_DISCLAIMER,
    }
    # The acquisition price is only meaningful (and only shown) to the owner.
    if owned_by_viewer:
        view["acquisition_price"] = asset.acquisition_price
    if listing:
        view["listing"] = {
            "listing_id": listing["_id"],
            "price": listing["price"],
            "minimum_price": listing["minimum_price"],
            "currency": listing.get("currency", config.CURRENCY_CODE),
            "status": listing["status"],
            "seller_alexander_id": listing.get("seller_alexander_id"),
            "created_at": listing.get("created_at"),
            "expires_at": listing.get("expires_at"),
        }
    return view


async def active_listing_for(asset_id: str) -> dict | None:
    return await db.listings.find_one({"asset_id": asset_id, "status": "ACTIVE"})


SORTS = {
    "PRICE_ASC": [("current_value_int", 1)],
    "PRICE_DESC": [("current_value_int", -1)],
    "NEWEST": [("created_at", -1)],
    "OLDEST": [("created_at", 1)],
}


def _price_key(doc: dict, listing_prices: dict) -> int:
    listing = listing_prices.get(doc["_id"])
    return int(listing or doc["current_value"])


async def discover(*, category=None, asset_type=None, country=None, city=None,
                   min_price=None, max_price=None, status="LISTED", sort="NEWEST",
                   page=1, page_size=config.ASSET_PAGE_SIZE,
                   viewer_user_id=None) -> dict:
    page_size = max(1, min(page_size, config.ASSET_PAGE_MAX_SIZE))
    page = max(1, page)

    query: dict = {"visibility": AssetVisibility.PUBLIC.value}
    if status and status != "ALL":
        query["status"] = status
    if category and category != "ALL":
        query["category"] = category
    if asset_type:
        query["asset_type"] = asset_type
    if country:
        query["location.country"] = country
    if city:
        query["location.city"] = city

    docs = await db.assets.find(query).to_list(1000)

    listing_map = {}
    if docs:
        listings = await db.listings.find(
            {"asset_id": {"$in": [d["_id"] for d in docs]}, "status": "ACTIVE"}
        ).to_list(1000)
        listing_map = {l["asset_id"]: l for l in listings}

    def effective_price(doc):
        listing = listing_map.get(doc["_id"])
        return int(listing["price"]) if listing else int(doc["current_value"])

    if min_price:
        docs = [d for d in docs if effective_price(d) >= int(min_price)]
    if max_price:
        docs = [d for d in docs if effective_price(d) <= int(max_price)]

    if sort == "PRICE_ASC":
        docs.sort(key=effective_price)
    elif sort == "PRICE_DESC":
        docs.sort(key=effective_price, reverse=True)
    elif sort == "OLDEST":
        docs.sort(key=lambda d: d.get("created_at", ""))
    else:
        docs.sort(key=lambda d: d.get("created_at", ""), reverse=True)

    total = len(docs)
    start = (page - 1) * page_size
    window = docs[start:start + page_size]

    items = [
        await public_view(Asset.from_mongo(d), viewer_user_id=viewer_user_id,
                          listing=listing_map.get(d["_id"]))
        for d in window
    ]
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": start + page_size < total,
    }


async def my_assets(user_id: str, *, category=None) -> dict:
    query = {"owner_user_id": user_id}
    if category and category != "ALL":
        query["category"] = category
    docs = await db.assets.find(query).sort("created_at", -1).to_list(500)
    listings = await db.listings.find(
        {"asset_id": {"$in": [d["_id"] for d in docs]}, "status": "ACTIVE"}
    ).to_list(500) if docs else []
    listing_map = {l["asset_id"]: l for l in listings}
    items = [
        await public_view(Asset.from_mongo(d), viewer_user_id=user_id,
                          listing=listing_map.get(d["_id"]))
        for d in docs
    ]
    return {"items": items, "total": len(items)}


async def portfolio(user_id: str) -> dict:
    docs = await db.assets.find({"owner_user_id": user_id}).to_list(1000)
    acquisition_total = sum(int(d.get("acquisition_price") or 0) for d in docs)
    current_total = sum(int(d["current_value"]) for d in docs)
    by_category: dict[str, int] = {}
    for doc in docs:
        by_category[doc["category"]] = by_category.get(doc["category"], 0) + 1
    listed = await db.listings.count_documents({"seller_user_id": user_id, "status": "ACTIVE"})
    return {
        "total_assets": len(docs),
        "total_acquisition_value": str(acquisition_total),
        "estimated_current_value": str(current_total),
        "assets_listed": listed,
        "by_category": by_category,
        "currency": config.CURRENCY_CODE,
        "disclaimer": "Alexander digital-world holdings. Not a real-world net worth.",
    }
