"""Phase 6 API — work, skills, career, learning, challenges, creation and the
Digital Life Command Center dashboard.

Every mutation derives the acting citizen from the authenticated session. Reward
amounts, XP, levels, reputation, earnings and completion states are never taken
from a client payload.
"""
from fastapi import APIRouter, Depends, Query, Request

from .. import config
from ..db import db
from ..deps import client_ip, get_onboarded_user
from ..errors import feature_disabled
from ..models import (
    ApplyWorkRequest, CareerUpdateRequest, CreateProductRequest, CreateWorkRequest,
    RejectWorkRequest, SubmitWorkRequest, UpdateProductRequest, User, WorkReviewRequest,
)
from ..services import (
    career_service, challenge_service, citizen_service, economy_service, product_service,
    work_service,
)

work_router = APIRouter(prefix="/work", tags=["work"])
skills_router = APIRouter(prefix="/skills", tags=["skills"])
career_router = APIRouter(prefix="/career", tags=["career"])
learning_router = APIRouter(prefix="/learning", tags=["learning"])
challenges_router = APIRouter(prefix="/challenges", tags=["challenges"])
products_router = APIRouter(prefix="/products", tags=["products"])
command_router = APIRouter(prefix="/command-center", tags=["dashboard"])


def require_flag(flag: str):
    if not config.FEATURE_FLAGS.get(flag):
        raise feature_disabled()


async def work_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("WORK_MARKET_ENABLED")
    return user


async def creator_user(user: User = Depends(get_onboarded_user)) -> User:
    require_flag("DIGITAL_PRODUCTS_ENABLED")
    return user


# ---------------------------------------------------------------------------
# Work market
# ---------------------------------------------------------------------------

@work_router.get("/listings")
async def listings(q: str | None = Query(None, max_length=60),
                   work_type: str | None = Query(None, max_length=16),
                   skill: str | None = Query(None, max_length=40),
                   city: str | None = Query(None, max_length=64),
                   status: str = Query("OPEN", max_length=16),
                   page: int = Query(1, ge=1),
                   page_size: int = Query(config.WORK_PAGE_SIZE, ge=1,
                                          le=config.WORK_PAGE_MAX_SIZE),
                   user: User = Depends(work_user)):
    return await work_service.search_listings(
        user.id, q=q, work_type=work_type, skill=skill, city=city, status=status,
        page=page, page_size=page_size,
    )


@work_router.post("/listings")
async def create_listing(payload: CreateWorkRequest, request: Request,
                         user: User = Depends(work_user)):
    work_service.limit("WORK_CREATE", user.id)
    return await work_service.create_listing(user.id, payload, ip=client_ip(request))


@work_router.get("/mine")
async def my_work(user: User = Depends(work_user)):
    return await work_service.my_work(user.id)


@work_router.get("/summary")
async def work_summary(city_id: str | None = Query(None, max_length=64),
                       user: User = Depends(work_user)):
    summary = {"open_listings": await db.work_listings.count_documents({"status": "OPEN"})}
    if city_id:
        summary["city"] = await work_service.city_work_summary(city_id)
    _ = user
    return summary


@work_router.get("/listings/{listing_id}")
async def listing_detail(listing_id: str, user: User = Depends(work_user)):
    return await work_service.get_listing(listing_id, user.id)


@work_router.post("/listings/{listing_id}/apply")
async def apply_for_work(listing_id: str, payload: ApplyWorkRequest, request: Request,
                         user: User = Depends(work_user)):
    work_service.limit("WORK_APPLY", user.id)
    return await work_service.apply(user.id, listing_id, payload, ip=client_ip(request))


@work_router.post("/listings/{listing_id}/close")
async def close_listing(listing_id: str, request: Request, user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.close_listing(user.id, listing_id, ip=client_ip(request))


@work_router.post("/applications/{application_id}/withdraw")
async def withdraw_application(application_id: str, request: Request,
                               user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.withdraw_application(user.id, application_id,
                                                   ip=client_ip(request))


@work_router.post("/applications/{application_id}/accept")
async def accept_application(application_id: str, request: Request,
                             user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.accept_application(user.id, application_id,
                                                 ip=client_ip(request))


@work_router.get("/orders/{work_order_id}")
async def work_order(work_order_id: str, user: User = Depends(work_user)):
    return await work_service.get_order(user.id, work_order_id)


@work_router.post("/orders/{work_order_id}/submit")
async def submit_work(work_order_id: str, payload: SubmitWorkRequest, request: Request,
                      user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.submit_work(user.id, work_order_id, payload,
                                          ip=client_ip(request))


@work_router.post("/orders/{work_order_id}/approve")
async def approve_work(work_order_id: str, request: Request, user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.approve_work(user.id, work_order_id, ip=client_ip(request))


@work_router.post("/orders/{work_order_id}/reject")
async def reject_work(work_order_id: str, payload: RejectWorkRequest, request: Request,
                      user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.reject_work(user.id, work_order_id, payload,
                                          ip=client_ip(request))


@work_router.post("/orders/{work_order_id}/cancel")
async def cancel_work(work_order_id: str, request: Request, user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.cancel_work(user.id, work_order_id, ip=client_ip(request))


@work_router.post("/orders/{work_order_id}/review")
async def review_work(work_order_id: str, payload: WorkReviewRequest, request: Request,
                      user: User = Depends(work_user)):
    work_service.limit("WORK_ACTION", user.id)
    return await work_service.review_work(user.id, work_order_id, payload,
                                          ip=client_ip(request))


# ---------------------------------------------------------------------------
# Skills, career, learning, challenges
# ---------------------------------------------------------------------------

@skills_router.get("")
async def my_skills(user: User = Depends(get_onboarded_user)):
    require_flag("SKILLS_ENABLED")
    return {
        "items": await career_service.skills_for(user.id),
        "catalogue": career_service.skill_catalogue(),
        "levels": config.SKILL_LEVEL_NAMES,
    }


@career_router.get("/me")
async def my_career(user: User = Depends(get_onboarded_user)):
    require_flag("CAREER_ENABLED")
    return await career_service.my_career(user.id)


@career_router.put("/me")
async def update_career(payload: CareerUpdateRequest, request: Request,
                        user: User = Depends(get_onboarded_user)):
    require_flag("CAREER_ENABLED")
    return await career_service.update_career(user.id, payload, ip=client_ip(request))


@career_router.get("/leaderboards")
async def leaderboards(user: User = Depends(get_onboarded_user)):
    return await career_service.leaderboards(user.id)


@career_router.get("/achievements")
async def achievements(user: User = Depends(get_onboarded_user)):
    require_flag("ACHIEVEMENTS_ENABLED")
    await career_service.sync_achievements(user.id)
    return {"items": await career_service.achievements_for(user.id)}


@learning_router.get("")
async def learning(user: User = Depends(get_onboarded_user)):
    require_flag("LEARNING_ENABLED")
    return {"items": await career_service.learning_catalogue(user.id)}


@learning_router.post("/{activity_code}/complete")
async def complete_learning(activity_code: str, user: User = Depends(get_onboarded_user)):
    require_flag("LEARNING_ENABLED")
    work_service.limit("LEARNING", user.id)
    return await career_service.complete_learning(user.id, activity_code.upper())


@challenges_router.get("")
async def challenges(user: User = Depends(get_onboarded_user)):
    require_flag("CHALLENGES_ENABLED")
    return await challenge_service.list_challenges(user.id)


@challenges_router.post("/{challenge_code}/claim")
async def claim_challenge(challenge_code: str, request: Request,
                          user: User = Depends(get_onboarded_user)):
    require_flag("CHALLENGES_ENABLED")
    work_service.limit("CHALLENGE", user.id)
    return await challenge_service.claim(user.id, challenge_code.upper(),
                                         ip=client_ip(request))


# ---------------------------------------------------------------------------
# Digital products (creator foundation)
# ---------------------------------------------------------------------------

@products_router.get("")
async def browse_products(q: str | None = Query(None, max_length=60),
                          product_type: str | None = Query(None, max_length=24),
                          page: int = Query(1, ge=1),
                          user: User = Depends(creator_user)):
    return await product_service.browse(user.id, q=q, product_type=product_type, page=page)


@products_router.post("")
async def create_product(payload: CreateProductRequest, request: Request,
                         user: User = Depends(creator_user)):
    product_service.limit("PRODUCT_CREATE", user.id)
    return await product_service.create_product(user.id, payload, ip=client_ip(request))


@products_router.get("/mine")
async def my_products(user: User = Depends(creator_user)):
    return await product_service.my_creations(user.id)


@products_router.get("/{product_id}")
async def product_detail(product_id: str, user: User = Depends(creator_user)):
    return await product_service.get_product(product_id, user.id)


@products_router.put("/{product_id}")
async def update_product(product_id: str, payload: UpdateProductRequest, request: Request,
                         user: User = Depends(creator_user)):
    product_service.limit("PRODUCT_CREATE", user.id)
    return await product_service.update_product(user.id, product_id, payload,
                                                ip=client_ip(request))


@products_router.post("/{product_id}/purchase")
async def purchase_product(product_id: str, request: Request,
                           user: User = Depends(creator_user)):
    product_service.limit("PRODUCT_PURCHASE", user.id)
    return await product_service.purchase(user.id, product_id, ip=client_ip(request))


# ---------------------------------------------------------------------------
# Digital Life Command Center
# ---------------------------------------------------------------------------

@command_router.get("")
async def command_center(user: User = Depends(get_onboarded_user)):
    """One composed payload for the dashboard: wealth, career, work, creation,
    world and society. Every value is derived by its owning service."""
    from ..services import (
        asset_service, business_service, messaging_service, notification_service, social_service,
    )

    await citizen_service.touch_presence(user.id)
    identity = await db.alexander_identities.find_one({"user_id": user.id}, {"alexander_id": 1})
    wallet = await economy_service.get_wallet(user.id)
    career = await career_service.my_career(user.id)
    work = await work_service.my_work(user.id)
    creations = await product_service.my_creations(user.id) \
        if config.FEATURE_FLAGS.get("DIGITAL_PRODUCTS_ENABLED") else {"summary": {}}
    world = await db.citizen_world.find_one({"user_id": user.id}) or {}
    city = await db.cities.find_one({"_id": world.get("current_city_id")}, {"name": 1}) \
        if world.get("current_city_id") else None
    home = await db.assets.find_one(
        {"_id": world.get("home_asset_id"), "owner_user_id": user.id}, {"name": 1}
    ) if world.get("home_asset_id") else None
    nearby = await citizen_service.nearby(user.id, limit=5)

    return {
        "identity": {"alexander_id": (identity or {}).get("alexander_id")},
        "wealth": {
            "wallet": economy_service.wallet_view(wallet) if wallet else None,
            "portfolio": await asset_service.portfolio(user.id),
        },
        "career": career,
        "work": {"summary": work["summary"], "active": work["active"][:4],
                 "applications": work["applications"][:4],
                 "open_listings": await db.work_listings.count_documents({"status": "OPEN"})},
        "creation": creations.get("summary", {}),
        "world": {
            "city": (city or {}).get("name"),
            "home": (home or {}).get("name"),
            "presence": world.get("presence"),
            "cities_visited": await db.visits.count_documents({"user_id": user.id}),
        },
        "society": {
            "counts": await social_service.counts(user.id),
            "unread_messages": await messaging_service.unread_total(user.id),
            "unread_notifications": await notification_service.unread_count(user.id),
            "nearby": nearby["items"],
            "city_population": nearby["citizen_count"],
        },
        "challenges": await challenge_service.list_challenges(user.id)
        if config.FEATURE_FLAGS.get("CHALLENGES_ENABLED") else {"items": []},
        # Phase 7 — entrepreneurship block (additive; no second dashboard).
        "business": await business_service.command_center_block(user.id)
        if config.FEATURE_FLAGS.get("BUSINESS_ENABLED") else None,
        "disclaimer": config.WORK_DISCLAIMER,
    }
