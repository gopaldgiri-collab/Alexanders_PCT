from fastapi import APIRouter, Depends, Query, Request

from .. import config
from ..deps import client_ip, get_onboarded_user
from ..errors import location_not_found, private_location
from ..models import LocationVisibilityRequest, SetHomeRequest, TravelRequest, User
from ..security import rate_limit
from ..services import citizen_world_service, world_service

world_router = APIRouter(prefix="/world", tags=["world"])
life_router = APIRouter(tags=["citizen-life"])


# ---------------------------------------------------------------------------
# World directory / exploration
# ---------------------------------------------------------------------------

@world_router.get("/explore")
async def explore(user: User = Depends(get_onboarded_user)):
    return await world_service.explore(viewer_user_id=user.id)


@world_router.get("/countries")
async def countries(_: User = Depends(get_onboarded_user)):
    return {"countries": await world_service.list_countries()}


@world_router.get("/countries/{identifier}")
async def country_detail(identifier: str, user: User = Depends(get_onboarded_user)):
    return await world_service.country_detail(identifier, viewer_user_id=user.id)


@world_router.get("/cities")
async def cities(country_id: str | None = Query(None),
                 limit: int = Query(config.WORLD_PAGE_SIZE * 2),
                 _: User = Depends(get_onboarded_user)):
    return {"cities": await world_service.list_cities(country_id=country_id, limit=limit)}


@world_router.get("/cities/{identifier}")
async def city_detail(identifier: str, category: str | None = Query(None),
                      user: User = Depends(get_onboarded_user)):
    return await world_service.city_detail(identifier, category=category, viewer_user_id=user.id)


@world_router.get("/cities/{identifier}/businesses")
async def city_businesses(identifier: str, limit: int = Query(8, ge=1, le=24),
                          user: User = Depends(get_onboarded_user)):
    """Phase 7 — businesses headquartered in an existing Alexander city."""
    if not config.FEATURE_FLAGS.get("BUSINESS_ENABLED"):
        return {"items": [], "total": 0, "hiring": 0}
    from ..db import db
    from ..services import business_service
    city = await db.cities.find_one(
        {"$or": [{"_id": identifier}, {"code": identifier}, {"city_code": identifier},
                 {"slug": identifier}]},
        {"_id": 1},
    )
    if not city:
        raise location_not_found()
    return await business_service.city_businesses(city["_id"], user.id, limit_count=limit)


@world_router.get("/districts/{identifier}")
async def district_detail(identifier: str, user: User = Depends(get_onboarded_user)):
    return await world_service.district_detail(identifier, viewer_user_id=user.id)


@world_router.get("/places/{identifier}")
async def place_detail(identifier: str, user: User = Depends(get_onboarded_user)):
    return await world_service.place_detail(identifier, viewer_user_id=user.id)


@world_router.get("/buildings/{identifier}")
async def building_detail(identifier: str, user: User = Depends(get_onboarded_user)):
    return await world_service.building_detail(identifier, viewer_user_id=user.id)


@world_router.get("/search")
async def search(q: str = Query(min_length=2, max_length=60),
                 user: User = Depends(get_onboarded_user)):
    return await world_service.search(q, viewer_user_id=user.id)


# ---------------------------------------------------------------------------
# Citizen life: location, home, travel
# ---------------------------------------------------------------------------

@life_router.get("/location/me")
async def my_location(user: User = Depends(get_onboarded_user)):
    return await citizen_world_service.my_world(user.id)


@life_router.put("/location/visibility")
async def set_visibility(payload: LocationVisibilityRequest,
                         user: User = Depends(get_onboarded_user)):
    return await citizen_world_service.set_location_visibility(
        user.id, payload.location_visibility
    )


@life_router.get("/location/citizen/{alexander_id}")
async def citizen_location(alexander_id: str, _: User = Depends(get_onboarded_user)):
    view = await citizen_world_service.public_location(alexander_id)
    if view is None:
        raise private_location()
    return view


@life_router.get("/home")
async def my_home(user: User = Depends(get_onboarded_user)):
    world = await citizen_world_service.my_world(user.id)
    return {"home": world["home"], "current_location": world["current_location"]}


@life_router.put("/home")
async def set_home(payload: SetHomeRequest, request: Request,
                   user: User = Depends(get_onboarded_user)):
    rate_limit(f"home-set:{user.id}", limit=20, window_seconds=60)
    return await citizen_world_service.set_home(user.id, payload.asset_id, ip=client_ip(request))


@life_router.delete("/home")
async def remove_home(request: Request, user: User = Depends(get_onboarded_user)):
    rate_limit(f"home-remove:{user.id}", limit=20, window_seconds=60)
    return await citizen_world_service.remove_home(user.id, ip=client_ip(request))


@life_router.post("/travel")
async def travel(payload: TravelRequest, request: Request,
                 user: User = Depends(get_onboarded_user)):
    """Server-controlled journey. Never changes ownership, balances or asset locations."""
    rate_limit(f"travel:{user.id}", limit=20, window_seconds=60)
    return await citizen_world_service.travel_to(
        user.id, payload.destination_city_id, ip=client_ip(request)
    )


@life_router.get("/travel")
async def travel_history(user: User = Depends(get_onboarded_user)):
    return await citizen_world_service.travel_history(user.id)


@life_router.get("/travel/{travel_id}")
async def travel_detail(travel_id: str, user: User = Depends(get_onboarded_user)):
    history = await citizen_world_service.travel_history(user.id, limit=200)
    for entry in history["travels"]:
        if entry["travel_id"] == travel_id:
            return entry
    raise location_not_found("This journey does not exist.")
