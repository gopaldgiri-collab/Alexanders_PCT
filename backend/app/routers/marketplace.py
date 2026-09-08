from fastapi import APIRouter, Depends, Query, Request

from .. import config
from ..db import db
from ..deps import client_ip, get_onboarded_user
from ..errors import order_not_found
from ..models import (
    CreateListingRequest, Order, PurchaseRequest, UpdateListingPriceRequest, User,
)
from ..security import rate_limit
from ..services import asset_service, marketplace_service

router = APIRouter(prefix="/marketplace", tags=["marketplace"])


@router.get("/listings")
async def listings(category: str | None = Query(None), asset_type: str | None = Query(None),
                   country: str | None = Query(None), city: str | None = Query(None),
                   min_price: str | None = Query(None), max_price: str | None = Query(None),
                   sort: str = Query("NEWEST"), page: int = Query(1),
                   page_size: int = Query(config.ASSET_PAGE_SIZE),
                   user: User = Depends(get_onboarded_user)):
    """Public discovery of assets currently listed for sale."""
    return await asset_service.discover(
        category=category, asset_type=asset_type, country=country, city=city,
        min_price=min_price, max_price=max_price, status="LISTED", sort=sort,
        page=page, page_size=page_size, viewer_user_id=user.id,
    )


@router.get("/listings/mine")
async def my_listings(user: User = Depends(get_onboarded_user)):
    return await marketplace_service.my_listings(user.id)


@router.post("/listings")
async def create_listing(payload: CreateListingRequest, request: Request,
                         user: User = Depends(get_onboarded_user)):
    rate_limit(f"listing-create:{user.id}", limit=20, window_seconds=60)
    return await marketplace_service.create_listing(
        user.id, payload.asset_id, payload.price,
        expires_at=payload.expires_at, ip=client_ip(request),
    )


@router.patch("/listings/{listing_id}/price")
async def update_price(listing_id: str, payload: UpdateListingPriceRequest, request: Request,
                       user: User = Depends(get_onboarded_user)):
    rate_limit(f"listing-price:{user.id}", limit=20, window_seconds=60)
    return await marketplace_service.update_listing_price(
        user.id, listing_id, payload.price, ip=client_ip(request)
    )


@router.post("/listings/{listing_id}/cancel")
async def cancel_listing(listing_id: str, request: Request,
                         user: User = Depends(get_onboarded_user)):
    rate_limit(f"listing-cancel:{user.id}", limit=20, window_seconds=60)
    return await marketplace_service.cancel_listing(user.id, listing_id, ip=client_ip(request))


@router.get("/orders")
async def my_orders(user: User = Depends(get_onboarded_user)):
    return await marketplace_service.my_orders(user.id)


@router.get("/orders/{order_id}")
async def order_detail(order_id: str, user: User = Depends(get_onboarded_user)):
    doc = await db.orders.find_one({
        "_id": order_id,
        "$or": [{"buyer_user_id": user.id}, {"seller_user_id": user.id}],
    })
    if not doc:
        raise order_not_found()
    return marketplace_service.order_view(Order.from_mongo(doc))


@router.post("/orders")
async def purchase(payload: PurchaseRequest, request: Request,
                   user: User = Depends(get_onboarded_user)):
    """Atomic purchase. Price, ownership and balance are all re-verified server-side."""
    rate_limit(f"purchase:{user.id}", limit=10, window_seconds=60)
    return await marketplace_service.purchase(
        user.id, payload.listing_id,
        idempotency_key=payload.idempotency_key, ip=client_ip(request),
    )
