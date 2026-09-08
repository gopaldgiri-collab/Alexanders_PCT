"""World asset catalogue seed.

Idempotent: every asset carries a stable `seed_key`, so restarts never duplicate
or reset anything. Existing users, wallets, balances and ownership are untouched.
"""
import logging

from .db import db
from .models import AssetStatus, Listing, Location, utcnow_iso
from .services import asset_service

logger = logging.getLogger("alexander.world")

LOCATIONS = [
    {"slug": "dubai-ae", "city": "Dubai", "region": "Dubai", "country": "United Arab Emirates"},
    {"slug": "mumbai-in", "city": "Mumbai", "region": "Maharashtra", "country": "India"},
    {"slug": "new-york-us", "city": "New York", "region": "New York", "country": "United States"},
    {"slug": "london-uk", "city": "London", "region": "England", "country": "United Kingdom"},
    {"slug": "paris-fr", "city": "Paris", "region": "Île-de-France", "country": "France"},
    {"slug": "tokyo-jp", "city": "Tokyo", "region": "Kantō", "country": "Japan"},
    {"slug": "singapore-sg", "city": "Singapore", "region": None, "country": "Singapore"},
    {"slug": "monaco-mc", "city": "Monte Carlo", "region": None, "country": "Monaco"},
]

PENTHOUSE_IMG = "https://images.unsplash.com/photo-1783522712370-c23f9d8a5d29?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
PENTHOUSE_ALT = "https://images.unsplash.com/photo-1764084221030-8024b4a6c1ac?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
ROOFTOP_IMG = "https://images.unsplash.com/photo-1776363284806-873eeef565a7?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
VILLA_IMG = "https://images.unsplash.com/photo-1613490493576-7fde63acd811?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
VILLA_ALT = "https://images.unsplash.com/photo-1580587771525-78b9dba3b914?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
SUPERCAR_IMG = "https://images.unsplash.com/photo-1581439645268-ea7bbe6bd091?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
SUPERCAR_ALT = "https://images.unsplash.com/photo-1617814086906-d847a8bc6fca?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
LUXCAR_IMG = "https://images.unsplash.com/photo-1567808291548-fc3ee04dbcf0?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
JET_IMG = "https://images.unsplash.com/photo-1625513123245-fcb02d69ad12?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
JET_ALT = "https://images.unsplash.com/photo-1661954864180-e61dea14208a?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
YACHT_IMG = "https://images.unsplash.com/photo-1759135695910-0a6aaaab6b14?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
YACHT_ALT = "https://images.unsplash.com/photo-1648997934392-7213a9ce50b7?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
TOWER_IMG = "https://images.unsplash.com/photo-1601534621851-c19ba5464244?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
TOWER_ALT = "https://images.unsplash.com/photo-1704959273930-b2d65db08ba2?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"
LANDMARK_IMG = "https://images.unsplash.com/photo-1582631608254-f75fdf938e19?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200"

# Mixed value ladder so a new citizen with 1,000,000 ALEX can still enter the market.
CATALOGUE = [
    {
        "seed_key": "world:dubai-marina-penthouse",
        "category": "PROPERTY", "asset_type": "PENTHOUSE", "location": "dubai-ae",
        "name": "Marina Sky Penthouse",
        "description": "A duplex penthouse above the Dubai Marina with a private sky terrace.",
        "base_value": 1_400_000_000,
        "media": {"primary_image": PENTHOUSE_IMG, "gallery": [PENTHOUSE_ALT, ROOFTOP_IMG]},
        "metadata": {"rooms": 6, "area_sqft": 9800, "floor": 78, "view": "Marina & Gulf",
                     "amenities": ["private pool", "sky terrace", "staff quarters"]},
    },
    {
        "seed_key": "world:manhattan-park-residence",
        "category": "PROPERTY", "asset_type": "APARTMENT", "location": "new-york-us",
        "name": "Park Line Residence",
        "description": "A corner residence overlooking Central Park with double-height glazing.",
        "base_value": 900_000_000,
        "media": {"primary_image": PENTHOUSE_ALT, "gallery": [ROOFTOP_IMG]},
        "metadata": {"rooms": 4, "area_sqft": 4100, "floor": 52, "view": "Central Park"},
    },
    {
        "seed_key": "world:mumbai-sea-villa",
        "category": "PROPERTY", "asset_type": "VILLA", "location": "mumbai-in",
        "name": "Bandra Sea Villa",
        "description": "A private sea-facing villa with a courtyard garden and infinity pool.",
        "base_value": 620_000_000,
        "media": {"primary_image": VILLA_IMG, "gallery": [VILLA_ALT]},
        "metadata": {"rooms": 7, "area_sqft": 12000, "view": "Arabian Sea",
                     "amenities": ["infinity pool", "courtyard", "private jetty access"]},
    },
    {
        "seed_key": "world:london-mayfair-office",
        "category": "PROPERTY", "asset_type": "OFFICE", "location": "london-uk",
        "name": "Mayfair Chambers",
        "description": "A restored Georgian office floor in the heart of Mayfair.",
        "base_value": 410_000_000,
        "media": {"primary_image": TOWER_ALT, "gallery": []},
        "metadata": {"area_sqft": 6400, "floor": 3, "grade": "A"},
    },
    {
        "seed_key": "world:monaco-supercar",
        "category": "VEHICLE", "asset_type": "SUPERCAR", "location": "monaco-mc",
        "name": "Obsidian GT Coupé",
        "description": "A track-bred coupé finished in satin obsidian, kept in Monte Carlo.",
        "base_value": 42_000_000,
        "media": {"primary_image": SUPERCAR_IMG, "gallery": [SUPERCAR_ALT, LUXCAR_IMG]},
        "metadata": {"manufacturer": "Aurelian", "model": "GT Obsidian", "year": 2026,
                     "top_speed_kph": 340},
    },
    {
        "seed_key": "world:tokyo-luxury-car",
        "category": "VEHICLE", "asset_type": "LUXURY_CAR", "location": "tokyo-jp",
        "name": "Ginza Midnight Saloon",
        "description": "A hand-finished touring saloon garaged in central Tokyo.",
        "base_value": 9_500_000,
        "media": {"primary_image": LUXCAR_IMG, "gallery": [SUPERCAR_ALT]},
        "metadata": {"manufacturer": "Kurogane", "model": "Midnight", "year": 2025},
    },
    {
        "seed_key": "world:global-private-jet",
        "category": "VEHICLE", "asset_type": "PRIVATE_JET", "location": "singapore-sg",
        "name": "Meridian Long-Range Jet",
        "description": "A long-range business jet with a twelve-seat cabin, based in Singapore.",
        "base_value": 780_000_000,
        "media": {"primary_image": JET_IMG, "gallery": [JET_ALT]},
        "metadata": {"manufacturer": "Meridian", "model": "LR-900", "year": 2026, "seats": 12,
                     "range_km": 13000},
    },
    {
        "seed_key": "world:riviera-superyacht",
        "category": "VEHICLE", "asset_type": "YACHT", "location": "monaco-mc",
        "name": "Alexandra Superyacht",
        "description": "An 88-metre superyacht with a helipad and submersible garage.",
        "base_value": 1_950_000_000,
        "media": {"primary_image": YACHT_IMG, "gallery": [YACHT_ALT]},
        "metadata": {"length_m": 88, "cabins": 9, "crew": 24, "year": 2024},
    },
    {
        "seed_key": "world:paris-landmark-tower",
        "category": "LANDMARK", "asset_type": "LANDMARK", "location": "paris-fr",
        "name": "Rive Lumière Tower",
        "description": "A digital landmark tower on the Alexander riverfront skyline.",
        "base_value": 2_400_000_000,
        "media": {"primary_image": LANDMARK_IMG, "gallery": [TOWER_IMG]},
        "metadata": {"height_m": 324, "opened": 2026, "visitors_per_year": 6000000},
    },
    {
        "seed_key": "world:singapore-tower-floors",
        "category": "BUILDING", "asset_type": "TOWER", "location": "singapore-sg",
        "name": "Meridian Tower · Upper Floors",
        "description": "Twelve upper floors of a mixed-use tower in the Alexander financial district.",
        "base_value": 1_100_000_000,
        "media": {"primary_image": TOWER_IMG, "gallery": [TOWER_ALT]},
        "metadata": {"floors": 12, "area_sqft": 148000, "use": "mixed"},
    },
    {
        "seed_key": "world:dubai-desert-land",
        "category": "LAND", "asset_type": "PLOT", "location": "dubai-ae",
        "name": "Dune Line Development Plot",
        "description": "A serviced development plot on the edge of the Alexander desert corridor.",
        "base_value": 260_000_000,
        "media": {"primary_image": VILLA_ALT, "gallery": []},
        "metadata": {"area_sqm": 42000, "zoning": "residential"},
    },
    {
        "seed_key": "world:collectible-first-citizen",
        "category": "DIGITAL_OBJECT", "asset_type": "COLLECTIBLE", "location": "london-uk",
        "name": "First Citizen Seal",
        "description": "A numbered founding seal minted for Alexander's first citizens.",
        "base_value": 480_000,
        "media": {"primary_image": ROOFTOP_IMG, "gallery": []},
        "metadata": {"edition": "founding", "series": 1, "supply": 500},
    },
    {
        "seed_key": "world:collectible-obsidian-plate",
        "category": "DIGITAL_OBJECT", "asset_type": "ART", "location": "tokyo-jp",
        "name": "Obsidian Plate No. 7",
        "description": "A generative obsidian-and-gold plate from the Alexander archive.",
        "base_value": 320_000,
        "media": {"primary_image": SUPERCAR_ALT, "gallery": []},
        "metadata": {"series": "Obsidian", "number": 7, "medium": "generative"},
    },
    {
        "seed_key": "world:experience-skyline-night",
        "category": "EXPERIENCE", "asset_type": "ACCESS_PASS", "location": "new-york-us",
        "name": "Skyline Night Access Pass",
        "description": "Permanent access to the Alexander skyline observation decks.",
        "base_value": 150_000,
        "media": {"primary_image": TOWER_ALT, "gallery": []},
        "metadata": {"transferable": True, "tier": "founder"},
    },
]


async def _ensure_locations() -> dict:
    by_slug = {}
    for entry in LOCATIONS:
        doc = await db.locations.find_one({"slug": entry["slug"]})
        if not doc:
            location = Location(**entry)
            await db.locations.insert_one(location.to_mongo())
            doc = await db.locations.find_one({"slug": entry["slug"]})
        by_slug[entry["slug"]] = doc
    return by_slug


async def seed_world_assets():
    """Creates the primary-market catalogue owned by no citizen yet."""
    locations = await _ensure_locations()
    created = 0
    for definition in CATALOGUE:
        if await db.assets.find_one({"seed_key": definition["seed_key"]}, {"_id": 1}):
            continue
        location = locations[definition["location"]]
        asset = await asset_service.create_asset(
            category=definition["category"],
            asset_type=definition["asset_type"],
            name=definition["name"],
            description=definition["description"],
            base_value=definition["base_value"],
            location_id=location["_id"],
            location={
                "location_id": location["_id"],
                "city": location["city"],
                "region": location.get("region"),
                "country": location["country"],
            },
            media=definition["media"],
            metadata=definition["metadata"],
            seed_key=definition["seed_key"],
        )
        # Primary market: offered by Alexander itself at the asset's base value.
        listing = Listing(
            asset_id=asset.id, asset_code=asset.asset_code,
            seller_user_id=None, seller_alexander_id="ALEXANDER",
            price=asset.base_value, minimum_price=asset.base_value,
        )
        await db.listings.insert_one(listing.to_mongo())
        await db.assets.update_one(
            {"_id": asset.id},
            {"$set": {"status": AssetStatus.LISTED.value, "updated_at": utcnow_iso()}},
        )
        created += 1
    if created:
        logger.info("Seeded %s world asset(s) into the primary market", created)
    return created
