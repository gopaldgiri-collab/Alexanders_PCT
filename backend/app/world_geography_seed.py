"""Phase 4 world geography seed. Idempotent, additive, and never resets Phase 1–3 data."""
import logging

from pymongo.errors import DuplicateKeyError

from .db import db
from .models import Building, City, Country, District, Place, utcnow_iso

logger = logging.getLogger("alexander.world")

COUNTRIES = [
    ("IN", "India", "Asia"), ("AE", "United Arab Emirates", "Middle East"),
    ("US", "United States", "North America"), ("GB", "United Kingdom", "Europe"),
    ("FR", "France", "Europe"), ("JP", "Japan", "Asia"),
    ("SG", "Singapore", "Asia"), ("CH", "Switzerland", "Europe"),
    ("AU", "Australia", "Oceania"), ("CA", "Canada", "North America"),
    ("MC", "Monaco", "Europe"),
]

# (city_code, name, country_code, timezone, lat, lng)
CITIES = [
    ("BOM", "Mumbai", "IN", "Asia/Kolkata", 19.076, 72.8777),
    ("PNQ", "Pune", "IN", "Asia/Kolkata", 18.5204, 73.8567),
    ("DEL", "Delhi", "IN", "Asia/Kolkata", 28.6139, 77.209),
    ("BLR", "Bengaluru", "IN", "Asia/Kolkata", 12.9716, 77.5946),
    ("HYD", "Hyderabad", "IN", "Asia/Kolkata", 17.385, 78.4867),
    ("DXB", "Dubai", "AE", "Asia/Dubai", 25.2048, 55.2708),
    ("AUH", "Abu Dhabi", "AE", "Asia/Dubai", 24.4539, 54.3773),
    ("NYC", "New York", "US", "America/New_York", 40.7128, -74.006),
    ("LAX", "Los Angeles", "US", "America/Los_Angeles", 34.0522, -118.2437),
    ("MIA", "Miami", "US", "America/New_York", 25.7617, -80.1918),
    ("SFO", "San Francisco", "US", "America/Los_Angeles", 37.7749, -122.4194),
    ("LON", "London", "GB", "Europe/London", 51.5072, -0.1276),
    ("PAR", "Paris", "FR", "Europe/Paris", 48.8566, 2.3522),
    ("TYO", "Tokyo", "JP", "Asia/Tokyo", 35.6762, 139.6503),
    ("SIN", "Singapore", "SG", "Asia/Singapore", 1.3521, 103.8198),
    ("ZRH", "Zurich", "CH", "Europe/Zurich", 47.3769, 8.5417),
    ("SYD", "Sydney", "AU", "Australia/Sydney", -33.8688, 151.2093),
    ("YYZ", "Toronto", "CA", "America/Toronto", 43.6532, -79.3832),
    ("MCM", "Monte Carlo", "MC", "Europe/Monaco", 43.7384, 7.4246),
]

# (district_code, name, city_code)
DISTRICTS = [
    ("DOWNTOWN-DXB", "Downtown Dubai", "DXB"),
    ("MARINA-DXB", "Dubai Marina", "DXB"),
    ("MANHATTAN-NYC", "Manhattan", "NYC"),
    ("MAYFAIR-LON", "Mayfair", "LON"),
    ("SHINJUKU-TYO", "Shinjuku", "TYO"),
    ("BANDRA-BOM", "Bandra", "BOM"),
    ("KOREGAON-PNQ", "Koregaon Park", "PNQ"),
    ("MARINABAY-SIN", "Marina Bay", "SIN"),
    ("PORT-MCM", "Port Hercule", "MCM"),
    ("RIVE-PAR", "Rive Lumière", "PAR"),
    ("BEVERLY-LAX", "Beverly Hills", "LAX"),
]

# (place_code, name, city_code, district_code|None, place_type)
PLACES = [
    ("PLACE-DXB-SKYDECK", "Alexander Sky Deck", "DXB", "DOWNTOWN-DXB", "LANDMARK"),
    ("PLACE-DXB-MARINAWALK", "Marina Walk", "DXB", "MARINA-DXB", "PUBLIC_PLACE"),
    ("PLACE-NYC-PARKLINE", "Park Line Promenade", "NYC", "MANHATTAN-NYC", "PARK"),
    ("PLACE-LON-CHAMBERS", "Mayfair Chambers Quarter", "LON", "MAYFAIR-LON", "OFFICE"),
    ("PLACE-TYO-GINZA", "Ginza Night Quarter", "TYO", "SHINJUKU-TYO", "SHOPPING"),
    ("PLACE-SIN-BAYFRONT", "Bayfront Financial Quarter", "SIN", "MARINABAY-SIN", "COMMERCIAL"),
    ("PLACE-MCM-HARBOUR", "Monte Carlo Harbour", "MCM", "PORT-MCM", "TRANSPORT"),
    ("PLACE-PAR-RIVE", "Rive Lumière Esplanade", "PAR", "RIVE-PAR", "LANDMARK"),
    ("PLACE-BOM-SEAFRONT", "Bandra Seafront", "BOM", "BANDRA-BOM", "PUBLIC_PLACE"),
    ("PLACE-PNQ-PARK", "Koregaon Gardens", "PNQ", "KOREGAON-PNQ", "PARK"),
]

# (building_code, name, city_code, district_code, place_code|None)
BUILDINGS = [
    ("BLDG-DXB-LUXTOWER", "Luxury Tower", "DXB", "DOWNTOWN-DXB", "PLACE-DXB-SKYDECK"),
    ("BLDG-DXB-MARINASKY", "Marina Sky Residences", "DXB", "MARINA-DXB", "PLACE-DXB-MARINAWALK"),
    ("BLDG-NYC-PARKLINE", "Park Line Tower", "NYC", "MANHATTAN-NYC", "PLACE-NYC-PARKLINE"),
    ("BLDG-LON-CHAMBERS", "Mayfair Chambers", "LON", "MAYFAIR-LON", "PLACE-LON-CHAMBERS"),
    ("BLDG-SIN-MERIDIAN", "Meridian Tower", "SIN", "MARINABAY-SIN", "PLACE-SIN-BAYFRONT"),
    ("BLDG-BOM-SEAVILLA", "Bandra Sea Estate", "BOM", "BANDRA-BOM", "PLACE-BOM-SEAFRONT"),
]

# Existing Phase 3 assets -> precise world placement. Economic data is never touched.
ASSET_PLACEMENT = {
    "world:dubai-marina-penthouse": ("DXB", "MARINA-DXB", "BLDG-DXB-MARINASKY"),
    "world:manhattan-park-residence": ("NYC", "MANHATTAN-NYC", "BLDG-NYC-PARKLINE"),
    "world:mumbai-sea-villa": ("BOM", "BANDRA-BOM", "BLDG-BOM-SEAVILLA"),
    "world:london-mayfair-office": ("LON", "MAYFAIR-LON", "BLDG-LON-CHAMBERS"),
    "world:monaco-supercar": ("MCM", "PORT-MCM", None),
    "world:tokyo-luxury-car": ("TYO", "SHINJUKU-TYO", None),
    "world:global-private-jet": ("SIN", "MARINABAY-SIN", None),
    "world:riviera-superyacht": ("MCM", "PORT-MCM", None),
    "world:paris-landmark-tower": ("PAR", "RIVE-PAR", None),
    "world:singapore-tower-floors": ("SIN", "MARINABAY-SIN", "BLDG-SIN-MERIDIAN"),
    "world:dubai-desert-land": ("DXB", "DOWNTOWN-DXB", None),
    "world:collectible-first-citizen": ("LON", "MAYFAIR-LON", None),
    "world:collectible-obsidian-plate": ("TYO", "SHINJUKU-TYO", None),
    "world:experience-skyline-night": ("NYC", "MANHATTAN-NYC", "BLDG-NYC-PARKLINE"),
}


async def _insert_if_missing(collection, document) -> dict:
    existing = await collection.find_one({"code": document.code})
    if existing:
        return existing
    try:
        await collection.insert_one(document.to_mongo())
    except DuplicateKeyError:
        pass
    return await collection.find_one({"code": document.code})


async def seed_world_geography():
    countries: dict[str, dict] = {}
    for code, name, continent in COUNTRIES:
        countries[code] = await _insert_if_missing(db.countries, Country(
            code=f"COUNTRY-{code}", country_code=code, name=name,
            description=f"{name} — an Alexander digital-world country.",
            metadata={"continent": continent},
        ))

    cities: dict[str, dict] = {}
    for code, name, country_code, timezone, lat, lng in CITIES:
        cities[code] = await _insert_if_missing(db.cities, City(
            code=f"CITY-{code}", city_code=code, name=name,
            country_id=countries[country_code]["_id"],
            timezone=timezone, latitude=lat, longitude=lng,
            description=f"{name} in the Alexander world.",
        ))

    districts: dict[str, dict] = {}
    for code, name, city_code in DISTRICTS:
        city = cities[city_code]
        districts[code] = await _insert_if_missing(db.districts, District(
            code=f"DISTRICT-{code}", name=name,
            city_id=city["_id"], country_id=city["country_id"],
        ))

    places: dict[str, dict] = {}
    for code, name, city_code, district_code, place_type in PLACES:
        city = cities[city_code]
        places[code] = await _insert_if_missing(db.places, Place(
            code=code, name=name, city_id=city["_id"], country_id=city["country_id"],
            district_id=districts[district_code]["_id"] if district_code else None,
            place_type=place_type,
        ))

    buildings: dict[str, dict] = {}
    for code, name, city_code, district_code, place_code in BUILDINGS:
        city = cities[city_code]
        buildings[code] = await _insert_if_missing(db.buildings, Building(
            code=code, name=name, city_id=city["_id"], country_id=city["country_id"],
            district_id=districts[district_code]["_id"] if district_code else None,
            place_id=places[place_code]["_id"] if place_code else None,
        ))

    mapped = await _map_assets(cities, districts, buildings)
    logger.info("World geography ready: %s countries, %s cities, %s assets placed",
                len(countries), len(cities), mapped)
    return mapped


async def _map_assets(cities, districts, buildings) -> int:
    """Adds world references to existing assets without changing any economic data."""
    by_name = {city["name"]: city for city in cities.values()}
    mapped = 0
    async for asset in db.assets.find({}):
        location = dict(asset.get("location") or {})
        if location.get("city_id"):
            continue

        placement = ASSET_PLACEMENT.get(asset.get("seed_key"))
        city = None
        district_code = building_code = None
        if placement:
            city_code, district_code, building_code = placement
            city = cities.get(city_code)
        if city is None:
            city = by_name.get(location.get("city"))
        if city is None:
            continue

        country = await db.countries.find_one({"_id": city["country_id"]}, {"name": 1})
        location.update({
            "country_id": city["country_id"],
            "country": country.get("name") if country else location.get("country"),
            "city_id": city["_id"],
            "city": city["name"],
            "city_code": city.get("city_code"),
        })
        if district_code and district_code in districts:
            location["district_id"] = districts[district_code]["_id"]
            location["district"] = districts[district_code]["name"]
        if building_code and building_code in buildings:
            location["building_id"] = buildings[building_code]["_id"]
            location["building"] = buildings[building_code]["name"]
            location["place_id"] = buildings[building_code].get("place_id")

        await db.assets.update_one(
            {"_id": asset["_id"]},
            {"$set": {"location": location, "location_id": city["_id"],
                      "updated_at": utcnow_iso()}},
        )
        mapped += 1
    return mapped
