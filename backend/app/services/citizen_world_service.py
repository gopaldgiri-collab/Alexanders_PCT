"""Citizen world state: current location, digital home, travel and visits.

Location is authoritative server-side. Travel never touches wallets, ownership,
asset locations or marketplace state.
"""
from pymongo.errors import DuplicateKeyError

from .. import config
from ..db import db
from ..errors import (
    city_not_active, home_not_owned, invalid_destination, invalid_home_property,
    location_not_found, travel_not_allowed,
)
from ..models import CitizenWorld, Travel, TravelStatus, Visit, WorldStatus, utcnow_iso
from . import audit_service, world_service


async def _default_city() -> dict | None:
    city = await db.cities.find_one({"city_code": config.DEFAULT_STARTING_CITY_CODE})
    return city or await db.cities.find_one({"status": WorldStatus.ACTIVE.value})


async def ensure_citizen_world(user_id: str, ip: str | None = None) -> CitizenWorld:
    doc = await db.citizen_world.find_one({"user_id": user_id})
    if doc:
        return CitizenWorld.from_mongo(doc)

    city = await _default_city()
    state = CitizenWorld(
        user_id=user_id,
        current_city_id=city["_id"] if city else None,
        current_country_id=city["country_id"] if city else None,
        presence="IN_CITY",
        location_visibility=config.DEFAULT_LOCATION_VISIBILITY,
        arrived_at=utcnow_iso(),
    )
    try:
        await db.citizen_world.insert_one(state.to_mongo())
    except DuplicateKeyError:
        return CitizenWorld.from_mongo(await db.citizen_world.find_one({"user_id": user_id}))
    if city:
        await _record_visit(user_id, city)
        await audit_service.record(
            "LOCATION_CHANGED", actor_user_id=user_id,
            metadata={"city": city["name"], "reason": "STARTING_LOCATION"}, ip=ip,
        )
    return state


def _activity_visibility(location_visibility: str | None) -> str:
    """World activities inherit Phase 4 location privacy — private by default."""
    if location_visibility == "PUBLIC":
        return "PUBLIC"
    if location_visibility == "FRIENDS_ONLY":
        return "CONNECTIONS"
    return "PRIVATE"


async def _record_world_activity(user_id: str, event_type: str, *, message: str,
                                 target_type: str | None = None, target_id: str | None = None,
                                 metadata: dict | None = None,
                                 location_visibility: str | None = None,
                                 once: bool = False):
    """Social side-effect only. Never breaks a Phase 4 world operation."""
    try:
        from . import activity_service
        await activity_service.record(
            user_id, event_type, target_type=target_type, target_id=target_id,
            message=message, metadata=metadata or {},
            visibility=_activity_visibility(location_visibility), once=once,
        )
    except Exception:  # pragma: no cover - defensive
        pass


async def _sync_badges(user_id: str):
    try:
        from . import badge_service
        await badge_service.sync(user_id)
    except Exception:  # pragma: no cover - defensive
        pass


async def _record_visit(user_id: str, city: dict):
    country = await db.countries.find_one({"_id": city["country_id"]}, {"name": 1})
    now = utcnow_iso()
    result = await db.visits.update_one(
        {"user_id": user_id, "city_id": city["_id"]},
        {"$set": {"last_visited_at": now, "updated_at": now,
                  "city_name": city["name"],
                  "country_id": city["country_id"],
                  "country_name": country.get("name") if country else None},
         "$inc": {"visit_count": 1}},
    )
    if result.matched_count == 0:
        visit = Visit(
            user_id=user_id, city_id=city["_id"], city_name=city["name"],
            country_id=city["country_id"],
            country_name=country.get("name") if country else None,
        )
        try:
            await db.visits.insert_one(visit.to_mongo())
        except DuplicateKeyError:
            pass


async def my_world(user_id: str) -> dict:
    from . import asset_service

    state = await ensure_citizen_world(user_id)
    city = await db.cities.find_one({"_id": state.current_city_id}) if state.current_city_id else None
    country = await db.countries.find_one({"_id": state.current_country_id}) if state.current_country_id else None
    home_asset = await db.assets.find_one({"_id": state.home_asset_id}) if state.home_asset_id else None
    home_city = await db.cities.find_one({"_id": state.home_city_id}) if state.home_city_id else None

    visits = await db.visits.find({"user_id": user_id}).sort("last_visited_at", -1).to_list(100)
    countries_visited = {v.get("country_id") for v in visits if v.get("country_id")}
    travels = await db.travels.find({"user_id": user_id}).sort("created_at", -1).to_list(10)

    portfolio = await asset_service.portfolio(user_id)
    assets = await db.assets.find({"owner_user_id": user_id},
                                  {"location": 1, "category": 1}).to_list(500)
    by_city: dict[str, int] = {}
    for asset in assets:
        name = (asset.get("location") or {}).get("city") or "Unplaced"
        by_city[name] = by_city.get(name, 0) + 1

    return {
        "presence": state.presence,
        "location_visibility": state.location_visibility,
        "current_location": {
            "city_id": city["_id"] if city else None,
            "city": city["name"] if city else None,
            "city_code": city.get("city_code") if city else None,
            "timezone": city.get("timezone") if city else None,
            "country": country["name"] if country else None,
            "country_id": country["_id"] if country else None,
            "arrived_at": state.arrived_at,
        },
        "home": {
            "asset_id": home_asset["_id"] if home_asset else None,
            "asset_code": home_asset.get("asset_code") if home_asset else None,
            "name": home_asset.get("name") if home_asset else None,
            "asset_type": home_asset.get("asset_type") if home_asset else None,
            "current_value": home_asset.get("current_value") if home_asset else None,
            "city": home_city["name"] if home_city else None,
            "country": (await db.countries.find_one(
                {"_id": home_city["country_id"]}, {"name": 1}
            ) or {}).get("name") if home_city else None,
            "occupancy": "OCCUPIED_BY_OWNER" if home_asset else None,
            "set_at": state.home_set_at,
        } if home_asset else None,
        "portfolio": portfolio,
        "assets_by_city": by_city,
        "cities_visited": len(visits),
        "countries_visited": len(countries_visited),
        "visits": [
            {"city_id": v["city_id"], "city": v.get("city_name"),
             "country": v.get("country_name"), "visit_count": v.get("visit_count", 1),
             "first_visited_at": v.get("first_visited_at"),
             "last_visited_at": v.get("last_visited_at")}
            for v in visits[:24]
        ],
        "recent_travel": [
            {"travel_id": t["_id"], "origin": t.get("origin_city_name"),
             "destination": t.get("destination_city_name"), "status": t.get("status"),
             "departed_at": t.get("departed_at"), "arrived_at": t.get("arrived_at")}
            for t in travels
        ],
        "disclaimer": config.WORLD_DISCLAIMER,
    }


# ---------------------------------------------------------------------------
# Digital home
# ---------------------------------------------------------------------------

async def set_home(user_id: str, asset_id: str, ip: str | None = None) -> dict:
    state = await ensure_citizen_world(user_id)
    asset = await db.assets.find_one({"$or": [{"_id": asset_id}, {"asset_code": asset_id}]})
    if not asset:
        raise location_not_found("This asset does not exist.")
    if asset.get("owner_user_id") != user_id:
        raise home_not_owned()
    if asset.get("category") != "PROPERTY" or asset.get("asset_type") not in config.RESIDENTIAL_ASSET_TYPES:
        raise invalid_home_property()
    if asset.get("status") in ("SUSPENDED", "RETIRED"):
        raise invalid_home_property("This property is not active.")

    city_id = (asset.get("location") or {}).get("city_id")
    if city_id:
        city = await db.cities.find_one({"_id": city_id})
        if not city or city.get("status") != WorldStatus.ACTIVE.value:
            raise invalid_home_property("This property is in a location that is not active.")

    now = utcnow_iso()
    await db.citizen_world.update_one(
        {"user_id": user_id},
        {"$set": {"home_asset_id": asset["_id"], "home_city_id": city_id,
                  "home_set_at": now, "updated_at": now}},
    )
    await audit_service.record(
        "HOME_ASSIGNED", actor_user_id=user_id,
        metadata={"asset_id": asset["_id"], "asset_code": asset.get("asset_code")}, ip=ip,
    )
    await _record_world_activity(
        user_id, "HOME_ESTABLISHED",
        message=f"Established a digital home: {asset.get('name')}",
        target_type="ASSET", target_id=asset["_id"],
        metadata={"asset_code": asset.get("asset_code"),
                  "city": (asset.get("location") or {}).get("city")},
        location_visibility=state.location_visibility,
    )
    await _sync_badges(user_id)
    _ = state
    return await my_world(user_id)


async def remove_home(user_id: str, ip: str | None = None) -> dict:
    """Only clears the designation — never sells, transfers or revalues anything."""
    await ensure_citizen_world(user_id)
    now = utcnow_iso()
    await db.citizen_world.update_one(
        {"user_id": user_id},
        {"$set": {"home_asset_id": None, "home_city_id": None, "home_set_at": None,
                  "updated_at": now}},
    )
    await audit_service.record("HOME_REMOVED", actor_user_id=user_id, ip=ip)
    return await my_world(user_id)


async def clear_home_if_lost(user_id: str, asset_id: str):
    """Called after an ownership change: a sold home stops being a home."""
    await db.citizen_world.update_one(
        {"user_id": user_id, "home_asset_id": asset_id},
        {"$set": {"home_asset_id": None, "home_city_id": None, "home_set_at": None,
                  "updated_at": utcnow_iso()}},
    )


async def set_location_visibility(user_id: str, visibility: str) -> dict:
    await ensure_citizen_world(user_id)
    await db.citizen_world.update_one(
        {"user_id": user_id},
        {"$set": {"location_visibility": visibility, "updated_at": utcnow_iso()}},
    )
    return await my_world(user_id)


# ---------------------------------------------------------------------------
# Travel
# ---------------------------------------------------------------------------

async def travel_to(user_id: str, destination_city_id: str, ip: str | None = None) -> dict:
    state = await ensure_citizen_world(user_id)
    destination = await db.cities.find_one(
        {"$or": [{"_id": destination_city_id}, {"city_code": destination_city_id.upper()}]}
    )
    if not destination:
        raise invalid_destination()
    if destination.get("status") != WorldStatus.ACTIVE.value:
        raise city_not_active()
    if destination["_id"] == state.current_city_id:
        raise travel_not_allowed("You are already in this city.")

    origin = await db.cities.find_one({"_id": state.current_city_id}) if state.current_city_id else None
    now = utcnow_iso()
    travel = Travel(
        user_id=user_id,
        origin_city_id=origin["_id"] if origin else None,
        origin_city_name=origin["name"] if origin else None,
        destination_city_id=destination["_id"],
        destination_city_name=destination["name"],
        status=TravelStatus.IN_TRANSIT.value,
        departed_at=now,
    )
    await db.travels.insert_one(travel.to_mongo())
    await audit_service.record(
        "TRAVEL_STARTED", actor_user_id=user_id,
        metadata={"travel_id": travel.id, "origin": travel.origin_city_name,
                  "destination": destination["name"]}, ip=ip,
    )

    # Phase 4 travel is instant: arrival and location update happen together.
    await db.travels.update_one(
        {"_id": travel.id, "status": TravelStatus.IN_TRANSIT.value},
        {"$set": {"status": TravelStatus.ARRIVED.value, "arrived_at": now, "updated_at": now}},
    )
    await db.citizen_world.update_one(
        {"user_id": user_id},
        {"$set": {"current_city_id": destination["_id"],
                  "current_country_id": destination["country_id"],
                  "current_district_id": None, "current_place_id": None,
                  "current_building_id": None,
                  "presence": "IN_CITY", "arrived_at": now, "updated_at": now}},
    )
    await _record_visit(user_id, destination)
    await audit_service.record(
        "TRAVEL_COMPLETED", actor_user_id=user_id,
        metadata={"travel_id": travel.id, "destination": destination["name"]}, ip=ip,
    )
    await audit_service.record(
        "LOCATION_CHANGED", actor_user_id=user_id,
        metadata={"city": destination["name"], "reason": "TRAVEL"}, ip=ip,
    )
    # Phase 5 social layer consumes this world event. It can never fail travel.
    await _record_world_activity(
        user_id, "TRAVEL_COMPLETED",
        message=f"Travelled to {destination['name']}",
        target_type="CITY", target_id=destination["_id"],
        metadata={"city": destination["name"], "origin": travel.origin_city_name},
        location_visibility=state.location_visibility,
    )
    await _record_world_activity(
        user_id, "CITY_VISITED",
        message=f"Arrived in {destination['name']}",
        target_type="CITY", target_id=destination["_id"],
        metadata={"city": destination["name"]},
        location_visibility=state.location_visibility, once=True,
    )
    await _sync_badges(user_id)

    return {
        "travel": {
            "travel_id": travel.id,
            "origin": travel.origin_city_name,
            "destination": destination["name"],
            "status": TravelStatus.ARRIVED.value,
            "departed_at": now,
            "arrived_at": now,
            "travel_method": travel.travel_method,
        },
        "world": await my_world(user_id),
    }


async def travel_history(user_id: str, limit: int = 50) -> dict:
    docs = await db.travels.find({"user_id": user_id}).sort("created_at", -1).to_list(limit)
    return {"travels": [
        {"travel_id": d["_id"], "origin": d.get("origin_city_name"),
         "destination": d.get("destination_city_name"), "status": d.get("status"),
         "travel_method": d.get("travel_method"), "departed_at": d.get("departed_at"),
         "arrived_at": d.get("arrived_at")}
        for d in docs
    ]}


async def public_location(alexander_id: str) -> dict | None:
    """Respects the citizen's own visibility setting; PRIVATE by default."""
    identity = await db.alexander_identities.find_one({"alexander_id": alexander_id})
    if not identity:
        return None
    state = await db.citizen_world.find_one({"user_id": identity["user_id"]})
    if not state or state.get("location_visibility") != "PUBLIC":
        return None
    city = await db.cities.find_one({"_id": state.get("current_city_id")}, {"name": 1})
    home_city = await db.cities.find_one({"_id": state.get("home_city_id")}, {"name": 1})
    return {
        "alexander_id": alexander_id,
        "current_city": city.get("name") if city else None,
        "home_city": home_city.get("name") if home_city else None,
    }


_ = world_service  # world reads live in world_service; kept for module cohesion
