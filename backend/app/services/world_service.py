"""World hierarchy reads: directory, explore, breadcrumbs and search.

The world only references Phase 3 assets — it never duplicates or owns them.
"""
from .. import config
from ..db import db
from ..errors import location_not_found
from ..models import Asset, City, Country, District, WorldStatus

COLLECTIONS = {
    "country": db.countries, "region": db.regions, "city": db.cities,
    "district": db.districts, "place": db.places, "building": db.buildings,
}


def entity_view(doc: dict, level: str) -> dict:
    if not doc:
        return None
    return {
        "id": doc["_id"], "level": level, "code": doc["code"], "name": doc["name"],
        "description": doc.get("description"), "status": doc.get("status"),
        "media": doc.get("media", {}), "metadata": doc.get("metadata", {}),
        "country_id": doc.get("country_id"), "city_id": doc.get("city_id"),
        "district_id": doc.get("district_id"), "place_id": doc.get("place_id"),
        "country_code": doc.get("country_code"), "city_code": doc.get("city_code"),
        "timezone": doc.get("timezone"), "place_type": doc.get("place_type"),
        "latitude": doc.get("latitude"), "longitude": doc.get("longitude"),
    }


async def _find(level: str, identifier: str) -> dict:
    doc = await COLLECTIONS[level].find_one(
        {"$or": [{"_id": identifier}, {"code": identifier.upper()}]}
    )
    if not doc:
        raise location_not_found()
    return doc


async def list_countries(include_inactive: bool = False) -> list[dict]:
    query = {} if include_inactive else {"status": WorldStatus.ACTIVE.value}
    docs = await db.countries.find(query).sort("name", 1).to_list(config.WORLD_PAGE_SIZE * 4)
    out = []
    for doc in docs:
        out.append({
            **entity_view(doc, "country"),
            "city_count": await db.cities.count_documents({"country_id": doc["_id"]}),
            "asset_count": await db.assets.count_documents({"location.country_id": doc["_id"]}),
            "citizen_count": await db.citizen_world.count_documents(
                {"current_country_id": doc["_id"]}),
        })
    return out


async def list_cities(*, country_id: str | None = None, limit: int = config.WORLD_PAGE_SIZE * 2,
                      include_inactive: bool = False) -> list[dict]:
    query: dict = {} if include_inactive else {"status": WorldStatus.ACTIVE.value}
    if country_id:
        query["country_id"] = country_id
    docs = await db.cities.find(query).sort("name", 1).to_list(limit)
    out = []
    for doc in docs:
        country = await db.countries.find_one({"_id": doc["country_id"]}, {"name": 1, "code": 1})
        out.append({
            **entity_view(doc, "city"),
            "country_name": country.get("name") if country else None,
            "asset_count": await db.assets.count_documents({"location.city_id": doc["_id"]}),
            "listing_count": await db.assets.count_documents(
                {"location.city_id": doc["_id"], "status": "LISTED"}),
            "district_count": await db.districts.count_documents({"city_id": doc["_id"]}),
            # Phase 5: digital-world population. No private identity is exposed.
            "citizen_count": await db.citizen_world.count_documents(
                {"current_city_id": doc["_id"]}),
        })
    return out


async def assets_in(*, city_id=None, country_id=None, district_id=None, building_id=None,
                    place_id=None, category=None, only_listed=False, limit=48,
                    viewer_user_id=None) -> list[dict]:
    from . import asset_service

    query: dict = {"visibility": "PUBLIC"}
    if city_id:
        query["location.city_id"] = city_id
    if country_id:
        query["location.country_id"] = country_id
    if district_id:
        query["location.district_id"] = district_id
    if building_id:
        query["location.building_id"] = building_id
    if place_id:
        query["location.place_id"] = place_id
    if category and category != "ALL":
        query["category"] = category
    if only_listed:
        query["status"] = "LISTED"

    docs = await db.assets.find(query).sort("created_at", -1).to_list(limit)
    listings = await db.listings.find(
        {"asset_id": {"$in": [d["_id"] for d in docs]}, "status": "ACTIVE"}
    ).to_list(limit) if docs else []
    listing_map = {l["asset_id"]: l for l in listings}
    return [
        await asset_service.public_view(Asset.from_mongo(d), viewer_user_id=viewer_user_id,
                                        listing=listing_map.get(d["_id"]))
        for d in docs
    ]


async def country_detail(identifier: str, viewer_user_id=None) -> dict:
    doc = await _find("country", identifier)
    return {
        **entity_view(doc, "country"),
        "cities": await list_cities(country_id=doc["_id"]),
        "assets": await assets_in(country_id=doc["_id"], only_listed=True, limit=12,
                                  viewer_user_id=viewer_user_id),
        "disclaimer": config.WORLD_DISCLAIMER,
    }


async def city_detail(identifier: str, *, category=None, viewer_user_id=None) -> dict:
    doc = await _find("city", identifier)
    country = await db.countries.find_one({"_id": doc["country_id"]})
    districts = await db.districts.find({"city_id": doc["_id"]}).sort("name", 1).to_list(50)
    places = await db.places.find({"city_id": doc["_id"]}).sort("name", 1).to_list(50)
    buildings = await db.buildings.find({"city_id": doc["_id"]}).sort("name", 1).to_list(50)
    return {
        **entity_view(doc, "city"),
        "country": entity_view(country, "country"),
        "districts": [entity_view(d, "district") for d in districts],
        "places": [entity_view(p, "place") for p in places],
        "buildings": [entity_view(b, "building") for b in buildings],
        "assets": await assets_in(city_id=doc["_id"], category=category,
                                  viewer_user_id=viewer_user_id),
        "citizen_count": await db.citizen_world.count_documents({"current_city_id": doc["_id"]}),
        "disclaimer": config.WORLD_DISCLAIMER,
    }


async def district_detail(identifier: str, viewer_user_id=None) -> dict:
    doc = await _find("district", identifier)
    city = await db.cities.find_one({"_id": doc["city_id"]})
    country = await db.countries.find_one({"_id": doc["country_id"]})
    return {
        **entity_view(doc, "district"),
        "city": entity_view(city, "city"),
        "country": entity_view(country, "country"),
        "places": [entity_view(p, "place") for p in
                   await db.places.find({"district_id": doc["_id"]}).to_list(50)],
        "buildings": [entity_view(b, "building") for b in
                      await db.buildings.find({"district_id": doc["_id"]}).to_list(50)],
        "assets": await assets_in(district_id=doc["_id"], viewer_user_id=viewer_user_id),
    }


async def place_detail(identifier: str, viewer_user_id=None) -> dict:
    doc = await _find("place", identifier)
    return {
        **entity_view(doc, "place"),
        "city": entity_view(await db.cities.find_one({"_id": doc["city_id"]}), "city"),
        "country": entity_view(await db.countries.find_one({"_id": doc["country_id"]}), "country"),
        "buildings": [entity_view(b, "building") for b in
                      await db.buildings.find({"place_id": doc["_id"]}).to_list(50)],
        "assets": await assets_in(place_id=doc["_id"], viewer_user_id=viewer_user_id),
    }


async def building_detail(identifier: str, viewer_user_id=None) -> dict:
    doc = await _find("building", identifier)
    return {
        **entity_view(doc, "building"),
        "city": entity_view(await db.cities.find_one({"_id": doc["city_id"]}), "city"),
        "country": entity_view(await db.countries.find_one({"_id": doc["country_id"]}), "country"),
        "district": entity_view(
            await db.districts.find_one({"_id": doc["district_id"]}) if doc.get("district_id") else None,
            "district"),
        "assets": await assets_in(building_id=doc["_id"], viewer_user_id=viewer_user_id),
    }


async def explore(viewer_user_id=None) -> dict:
    """Featured world overview — deliberately small and paginated elsewhere."""
    return {
        "world": {"code": config.WORLD_CODE, "name": config.WORLD_NAME},
        "countries": (await list_countries())[:10],
        "featured_cities": (await list_cities(limit=8)),
        "featured_assets": await assets_in(only_listed=True, limit=6,
                                           viewer_user_id=viewer_user_id),
        "disclaimer": config.WORLD_DISCLAIMER,
    }


async def search(term: str, viewer_user_id=None, limit: int = 8) -> dict:
    """Public search only: world geography, public assets and Alexander IDs."""
    pattern = {"$regex": term.strip()[:60], "$options": "i"}
    countries = await db.countries.find({"name": pattern}).to_list(limit)
    cities = await db.cities.find({"name": pattern}).to_list(limit)
    districts = await db.districts.find({"name": pattern}).to_list(limit)
    places = await db.places.find({"name": pattern}).to_list(limit)
    buildings = await db.buildings.find({"name": pattern}).to_list(limit)
    assets = await db.assets.find(
        {"name": pattern, "visibility": "PUBLIC"}, {"_id": 1, "asset_code": 1, "name": 1,
                                                    "category": 1, "location": 1}
    ).to_list(limit)
    identities = await db.alexander_identities.find(
        {"alexander_id": pattern}, {"alexander_id": 1, "user_id": 1}
    ).to_list(limit * 4)
    # Phase 5: citizen results respect profile visibility, discovery and blocks.
    citizens = []
    if viewer_user_id:
        from . import citizen_service
        for identity in identities:
            if identity["user_id"] == viewer_user_id:
                continue
            if not await citizen_service.is_discoverable(identity["user_id"], viewer_user_id):
                continue
            citizens.append({"alexander_id": identity["alexander_id"]})
            if len(citizens) >= limit:
                break
    return {
        "countries": [entity_view(d, "country") for d in countries],
        "cities": [entity_view(d, "city") for d in cities],
        "districts": [entity_view(d, "district") for d in districts],
        "places": [entity_view(d, "place") for d in places],
        "buildings": [entity_view(d, "building") for d in buildings],
        "assets": [{"asset_id": d["_id"], "asset_code": d.get("asset_code"),
                    "name": d.get("name"), "category": d.get("category"),
                    "city": (d.get("location") or {}).get("city")} for d in assets],
        "citizens": citizens,
    }
