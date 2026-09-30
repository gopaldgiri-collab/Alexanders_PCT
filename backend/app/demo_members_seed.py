"""Idempotent starter demo members so Discover is never empty for early members.

Demo members are flagged `is_demo` (users + identities), cannot log in (no password),
and accept no connections, messages or experience invites.
"""
import logging
from datetime import date

from .db import db
from .models import (
    DatingProfileUpdateRequest, PeopleProfileUpdateRequest, User, UserSettings, utcnow_iso,
)
from .services import dating_service, onboarding_service, profile_service

logger = logging.getLogger("alexander.demo")

DEMO_MEMBERS = [
    {"slug": "bom_w27", "age": 27, "city": "BOM", "home_city": "Mumbai", "home_country": "India",
     "gender": "WOMAN", "headline": "Architect & café sketcher",
     "intro": "Designing homes by day, hunting the best filter coffee in Bandra by weekend. Looking for someone who loves long walks and longer conversations.",
     "occupation": "Architect", "interests": ["Design", "Travel", "Coffee", "Books", "Yoga"],
     "looking_for": ["DATING", "FRIENDSHIP"], "lifestyle": ["Early bird", "Foodie"],
     "languages": ["English", "Hindi", "Marathi"], "intent": "SERIOUS_RELATIONSHIP"},
    {"slug": "bom_m30", "age": 30, "city": "BOM", "home_city": "Mumbai", "home_country": "India",
     "gender": "MAN", "headline": "Product manager & cricket captain",
     "intro": "Building apps, playing cricket at Oval Maidan and always up for trying a new street-food spot. Happy to meet founders, runners and fellow food lovers.",
     "occupation": "Product manager", "interests": ["Startups", "Cricket", "Food", "Technology", "Running"],
     "looking_for": ["FRIENDSHIP", "NETWORKING", "ACTIVITIES"], "lifestyle": ["Active lifestyle", "Career-focused"],
     "languages": ["English", "Hindi"], "intent": None},
    {"slug": "dxb_w25", "age": 25, "city": "DXB", "home_city": "Dubai", "home_country": "UAE",
     "gender": "WOMAN", "headline": "Marketing lead, sunset chaser",
     "intro": "New-ish to Dubai and loving it. Salsa on Thursdays, brunch on Fridays, photography whenever the light is good.",
     "occupation": "Marketing lead", "interests": ["Fashion", "Food", "Dance", "Travel", "Photography"],
     "looking_for": ["DATING", "MEETING_PEOPLE"], "lifestyle": ["Always out", "Social drinker"],
     "languages": ["English", "Spanish"], "intent": "DATING"},
    {"slug": "dxb_m29", "age": 29, "city": "DXB", "home_city": "Dubai", "home_country": "UAE",
     "gender": "MAN", "headline": "Pilot, desert driver, home chef",
     "intro": "When I'm not flying I'm driving out to the dunes or cooking for friends. Looking for someone curious about the world.",
     "occupation": "Airline pilot", "interests": ["Travel", "Cars", "Cooking", "Fitness", "Surfing"],
     "looking_for": ["DATING", "ACTIVITIES"], "lifestyle": ["Frequent traveller", "Active lifestyle"],
     "languages": ["English", "Arabic", "French"], "intent": "MEETING_SOMEONE"},
    {"slug": "lon_w32", "age": 32, "city": "LON", "home_city": "London", "home_country": "UK",
     "gender": "WOMAN", "headline": "Researcher, runner, theatre fan",
     "intro": "Medical researcher who unwinds with park runs and West End shows. Looking for friends to explore London's galleries and supper clubs with.",
     "occupation": "Medical researcher", "interests": ["Running", "Theatre", "Books", "Cooking", "Art"],
     "looking_for": ["FRIENDSHIP", "MEETING_PEOPLE"], "lifestyle": ["Early bird", "Pet lover"],
     "languages": ["English", "German"], "intent": None},
    {"slug": "lon_m27", "age": 27, "city": "LON", "home_city": "London", "home_country": "UK",
     "gender": "MAN", "headline": "Engineer & jazz pianist",
     "intro": "Code by day, jazz by night. Record shops, film cameras and board-game evenings are my happy place.",
     "occupation": "Software engineer", "interests": ["Music", "Gaming", "Photography", "Technology", "Board games"],
     "looking_for": ["DATING", "FRIENDSHIP"], "lifestyle": ["Night owl", "Homebody"],
     "languages": ["English", "Mandarin"], "intent": "FRIENDSHIP_FIRST"},
]


def _birth_date(age: int) -> str:
    today = date.today()
    return date(today.year - age, 1, 15).isoformat()


async def _seed_one(m: dict):
    email = f"demo.{m['slug']}@demo.alexanders.life"
    existing = await db.users.find_one({"email": email}, {"onboarding_status": 1})
    if existing and existing.get("onboarding_status") == "COMPLETED":
        return False
    if existing:
        uid = existing["_id"]
    else:
        user = User(email=email, password_hash=None, auth_providers=[])
        await db.users.insert_one(user.to_mongo())
        uid = user.id
    await db.users.update_one({"_id": uid}, {"$set": {"is_demo": True}})

    await onboarding_service.start(uid)
    await db.alexander_identities.update_one({"user_id": uid}, {"$set": {"is_demo": True}})
    await onboarding_service.save_people(uid, PeopleProfileUpdateRequest(
        headline=m["headline"], intro=m["intro"], birth_date=_birth_date(m["age"]),
        home_city=m["home_city"], home_country=m["home_country"], languages=m["languages"],
        interests=m["interests"], looking_for=m["looking_for"], lifestyle_tags=m["lifestyle"],
        occupation=m["occupation"]))
    await onboarding_service.complete(uid)

    await db.avatars.update_one({"user_id": uid}, {"$set": {
        "source": "PRESET", "preset_id": "demo", "image_url": f"/images/demo/{m['slug']}.jpg",
        "updated_at": utcnow_iso()}})
    city = await db.cities.find_one({"city_code": m["city"]}, {"_id": 1, "country_id": 1})
    if city:
        await db.citizen_world.update_one({"user_id": uid}, {"$set": {
            "current_city_id": city["_id"], "current_country_id": city["country_id"]}})

    settings = UserSettings(user_id=uid).to_mongo()
    await db.settings.update_one({"user_id": uid}, {"$setOnInsert": settings}, upsert=True)
    await db.settings.update_one({"user_id": uid}, {"$set": {
        "allow_connection_requests": "NOBODY", "allow_messages_from": "NOBODY",
        "allow_experience_invites_from": "NOBODY", "show_online_status": False}})

    if m["intent"]:
        await dating_service.update_profile(uid, DatingProfileUpdateRequest(
            intent=m["intent"], gender=m["gender"], interested_in=["EVERYONE"], enabled=True))
    return True


async def seed_demo_members():
    created = 0
    for m in DEMO_MEMBERS:
        try:
            created += bool(await _seed_one(m))
        except Exception as exc:  # never block startup
            logger.error("Demo member %s failed: %s", m["slug"], exc)
    if created:
        logger.info("Seeded %d demo member(s)", created)


# Additive profile depth for the fictional starter members (only fills empty fields).
DEMO_DEPTH = {
    "bom_w27": {"home_region": "Maharashtra", "extra": ["Fiction", "Bollywood films", "Chai", "Beaches"],
                "places_visited": ["Goa", "Lisbon"], "want_to_visit": ["Japan", "Kyoto"],
                "quick": {"COFFEE_OR_CHAI": "Chai", "MOUNTAINS_OR_BEACH": "Beach", "DREAM_DESTINATION": "Kyoto in spring"},
                "prompts": {"PERFECT_DAY": "a sketchbook, a quiet café in Bandra and a sunset at Carter Road.",
                            "LETS_TALK_ABOUT": "old Bombay buildings and the stories behind them."}},
    "bom_m30": {"home_region": "Maharashtra", "extra": ["Street food", "Bollywood music", "Entrepreneurship"],
                "places_visited": ["Pune", "Dubai"], "want_to_visit": ["London", "Australia"],
                "quick": {"FAVOURITE_SPORT": "Cricket", "MORNING_OR_NIGHT": "Early morning", "FAVOURITE_SPORTSPERSON": "Rahul Dravid"},
                "prompts": {"MAKE_ME_LAUGH": "a terrible cricket commentary impression.",
                            "NEXT_ADVENTURE": "running my first full marathon."}},
    "dxb_w25": {"home_region": "Dubai", "extra": ["Pop", "Desserts", "City breaks"],
                "places_visited": ["Barcelona", "Mumbai"], "want_to_visit": ["Bali", "Japan"],
                "quick": {"COFFEE_OR_CHAI": "Coffee", "IDEAL_SUNDAY": "Beach brunch then a salsa class"},
                "prompts": {"CANT_LIVE_WITHOUT": "golden-hour light and a good playlist.",
                            "WANT_TO_LEARN": "Arabic calligraphy."}},
    "dxb_m29": {"home_region": "Dubai", "extra": ["Road trips", "Adventure", "Italian food", "F1"],
                "places_visited": ["Japan", "Iceland", "London"], "want_to_visit": ["Patagonia"],
                "quick": {"MOUNTAINS_OR_BEACH": "Mountains", "BEST_FOOD": "Fresh pasta in Bologna"},
                "prompts": {"FRIENDS_DESCRIBE": "the one who always knows a hidden viewpoint.",
                            "UNPOPULAR_OPINION": "airport food can be genuinely great."}},
    "lon_w32": {"home_region": "England", "extra": ["Biography", "Mystery", "Classical music"],
                "places_visited": ["Edinburgh", "Paris"], "want_to_visit": ["Mumbai", "India"],
                "quick": {"BOOK_CHANGED_ME": "The Emperor of All Maladies", "MORNING_OR_NIGHT": "Early morning"},
                "prompts": {"PERFECT_DAY": "a park run, a long lunch and a West End matinee.",
                            "LETS_TALK_ABOUT": "the science behind everyday things."}},
    "lon_m27": {"home_region": "England", "extra": ["Jazz", "Sci-fi", "Indie"],
                "places_visited": ["Tokyo", "Berlin"], "want_to_visit": ["Dubai", "New York"],
                "quick": {"COMFORT_MOVIE": "Spirited Away", "TALK_FOR_HOURS": "Vinyl pressings and synths"},
                "prompts": {"MAKE_ME_LAUGH": "losing gracefully at board games (I never do).",
                            "WANT_TO_LEARN": "how to cook a proper curry."}},
}


async def enrich_demo_members():
    for m in DEMO_MEMBERS:
        depth = DEMO_DEPTH.get(m["slug"])
        user = await db.users.find_one({"email": f"demo.{m['slug']}@demo.alexanders.life",
                                        "is_demo": True}, {"_id": 1})
        if not depth or not user:
            continue
        profile = await db.citizen_profiles.find_one({"user_id": user["_id"]}) or {}
        if profile.get("prompts"):
            continue
        interests = list(dict.fromkeys((profile.get("interests") or []) + depth["extra"]))[:25]
        await db.citizen_profiles.update_one({"user_id": user["_id"]}, {"$set": {
            "home_region": depth["home_region"], "interests": interests,
            "places_visited": depth["places_visited"], "want_to_visit": depth["want_to_visit"],
            "quick_answers": [{"key": k, "answer": v} for k, v in depth["quick"].items()],
            "prompts": [{"key": k, "answer": v} for k, v in depth["prompts"].items()],
            "updated_at": utcnow_iso()}})
