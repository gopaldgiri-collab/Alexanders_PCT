from fastapi import APIRouter, Depends, Query

from .. import config
from ..deps import get_onboarded_user
from ..models import User
from ..services import asset_service, ownership_service

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("/categories")
async def categories(_: User = Depends(get_onboarded_user)):
    return {
        "categories": [
            {"category": name, "code": definition["code"], "types": definition["types"],
             "open": bool(definition["types"])}
            for name, definition in config.ASSET_CATEGORIES.items()
        ],
        "tradeable": config.TRADEABLE_CATEGORIES,
        "disclaimer": config.ASSET_DISCLAIMER,
    }


@router.get("/mine")
async def mine(category: str | None = Query(None), user: User = Depends(get_onboarded_user)):
    return await asset_service.my_assets(user.id, category=category)


@router.get("/portfolio")
async def portfolio(user: User = Depends(get_onboarded_user)):
    return await asset_service.portfolio(user.id)


@router.get("")
async def discover(category: str | None = Query(None), asset_type: str | None = Query(None),
                   country: str | None = Query(None), city: str | None = Query(None),
                   min_price: str | None = Query(None), max_price: str | None = Query(None),
                   status: str = Query("ALL"), sort: str = Query("NEWEST"),
                   page: int = Query(1), page_size: int = Query(config.ASSET_PAGE_SIZE),
                   user: User = Depends(get_onboarded_user)):
    return await asset_service.discover(
        category=category, asset_type=asset_type, country=country, city=city,
        min_price=min_price, max_price=max_price, status=status, sort=sort,
        page=page, page_size=page_size, viewer_user_id=user.id,
    )


@router.get("/{asset_id}")
async def detail(asset_id: str, user: User = Depends(get_onboarded_user)):
    asset = await asset_service.require_asset(asset_id)
    listing = await asset_service.active_listing_for(asset.id)
    view = await asset_service.public_view(asset, viewer_user_id=user.id, listing=listing)
    view["ownership_history"] = await ownership_service.history(asset.id)
    return view


@router.get("/{asset_id}/history")
async def history(asset_id: str, _: User = Depends(get_onboarded_user)):
    asset = await asset_service.require_asset(asset_id)
    return {"asset_id": asset.id, "asset_code": asset.asset_code,
            "history": await ownership_service.history(asset.id)}
