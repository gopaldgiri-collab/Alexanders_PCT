"""Transparent, modular compatibility scoring.

This is deliberately NOT an AI system and never claims to be one. Every point
of a score comes from a named, explainable signal (shared interests, intent,
broad location, age preference, lifestyle, languages, mutual connections,
profile completeness). Signals are pure functions over a `PersonContext`, so a
future recommendation engine can replace or re-weight them without a rewrite.

Privacy: a signal only uses a target's field when that field is visible to the
viewer (e.g. hidden age or location never contributes to a score).
"""
from dataclasses import dataclass, field

from .. import config
from ..db import db
from . import citizen_service, profile_service, social_service

ROMANTIC_INTENTS = {"SERIOUS_RELATIONSHIP", "DATING", "MEETING_SOMEONE"}
SOCIAL_INTENTS = {"FRIENDSHIP_FIRST", "CASUAL_SOCIAL"}
GENDER_FOR_PREFERENCE = {"WOMEN": "WOMAN", "MEN": "MAN"}


@dataclass
class PersonContext:
    user_id: str
    alexander_id: str | None = None
    age: int | None = None
    age_visible: bool = True
    home_city: str | None = None
    home_country: str | None = None
    location_visible: bool = True
    world_city_id: str | None = None
    interests: set = field(default_factory=set)
    looking_for: set = field(default_factory=set)
    lifestyle: set = field(default_factory=set)
    languages: set = field(default_factory=set)
    travel: set = field(default_factory=set)
    activities: set = field(default_factory=set)
    connections: set = field(default_factory=set)
    completeness: int = 0
    dating: dict | None = None
    profile: dict = field(default_factory=dict)
    last_seen_at: str | None = None
    joined_at: str | None = None


def _lower(values) -> set:
    return {v.strip().lower() for v in values or [] if isinstance(v, str) and v.strip()}


async def load_context(user_id: str, *, identity: dict | None = None,
                       with_connections: bool = True) -> PersonContext:
    profile = await profile_service.raw_profile(user_id)
    settings = await citizen_service.read_settings(user_id)
    avatar = await db.avatars.find_one({"user_id": user_id}, {"source": 1})
    world = await db.citizen_world.find_one({"user_id": user_id}, {"current_city_id": 1,
                                                                    "location_visibility": 1})
    dating = await db.dating_profiles.find_one({"user_id": user_id})
    identity = identity or await db.alexander_identities.find_one(
        {"user_id": user_id}, {"alexander_id": 1, "created_at": 1})
    world_city = None
    if world and settings.show_current_city and \
            (world.get("location_visibility") or "PRIVATE") == "PUBLIC":
        world_city = world.get("current_city_id")
    return PersonContext(
        user_id=user_id,
        alexander_id=(identity or {}).get("alexander_id"),
        age=profile_service.age_from(profile.get("birth_date")),
        age_visible=bool(settings.show_age),
        home_city=(profile.get("home_city") or "").strip().lower() or None,
        home_country=(profile.get("home_country") or "").strip().lower() or None,
        location_visible=bool(settings.show_location),
        world_city_id=world_city,
        interests=_lower(profile.get("interests")),
        looking_for=set(profile.get("looking_for") or []),
        lifestyle=_lower(profile.get("lifestyle_tags")),
        languages=_lower(profile.get("languages")),
        travel=_lower(profile.get("travel_interests")),
        activities=_lower((dating or {}).get("activities")),
        connections=set(await social_service.connection_ids(user_id)) if with_connections else set(),
        completeness=profile_service.completeness_from(profile, avatar)["percent"],
        dating=dating if (dating or {}).get("enabled") else None,
        profile=profile,
        last_seen_at=profile.get("last_seen_at"),
        joined_at=(identity or {}).get("created_at"),
    )


# ---------------------------------------------------------------------------
# Dating eligibility (hard filters, both directions)
# ---------------------------------------------------------------------------

def _gender_ok(preferences: list[str], gender: str | None) -> bool:
    prefs = set(preferences or [])
    if not prefs or "EVERYONE" in prefs:
        return True
    return any(GENDER_FOR_PREFERENCE.get(p) == gender for p in prefs)


def dating_compatible(viewer: PersonContext, target: PersonContext,
                      connected: bool = False) -> bool:
    """Both must have an enabled dating profile, be adults and fit each other's preferences."""
    a, b = viewer.dating, target.dating
    if not a or not b:
        return False
    if b.get("visibility") == "HIDDEN":
        return False
    if b.get("visibility") == "CONNECTIONS" and not connected:
        return False
    # Dating preferences must be configured on both sides (explicit opt-in).
    if not a.get("intent") or not b.get("intent"):
        return False
    if not a.get("interested_in") or not b.get("interested_in"):
        return False
    if viewer.age is None or target.age is None:
        return False
    if viewer.age < config.MINIMUM_AGE or target.age < config.MINIMUM_AGE:
        return False
    if not (a.get("age_min", 18) <= target.age <= a.get("age_max", 99)):
        return False
    if not (b.get("age_min", 18) <= viewer.age <= b.get("age_max", 99)):
        return False
    if not _gender_ok(a.get("interested_in"), b.get("gender")):
        return False
    if not _gender_ok(b.get("interested_in"), a.get("gender")):
        return False
    return True


# ---------------------------------------------------------------------------
# Signals — each returns (fraction 0..1, human reason | None)
# ---------------------------------------------------------------------------

def _pretty(values) -> list[str]:
    return sorted(v.title() if v.islower() else v for v in values)


def signal_shared_interests(v: PersonContext, t: PersonContext, mode: str):
    common = v.interests & t.interests
    if not common:
        return 0.0, None
    fraction = min(1.0, len(common) / max(1, min(len(v.interests), len(t.interests), 5)))
    return fraction, f"You both like {', '.join(_pretty(common)[:3])}"


def signal_intent(v: PersonContext, t: PersonContext, mode: str):
    if mode == "DATE" and v.dating and t.dating:
        a, b = v.dating.get("intent"), t.dating.get("intent")
        if a and a == b:
            return 1.0, f"Both here for {config.DATING_INTENT_OPTIONS.get(a, a).lower()}"
        if a and b and ((a in ROMANTIC_INTENTS and b in ROMANTIC_INTENTS) or
                        (a in SOCIAL_INTENTS and b in SOCIAL_INTENTS)):
            return 0.6, "Looking for similar things"
        return 0.1, None
    common = v.looking_for & t.looking_for
    if mode == "CONNECT":
        common = common - {"DATING"}
    if not common:
        return 0.0, None
    label = config.LOOKING_FOR_OPTIONS.get(sorted(common)[0], "").lower()
    return min(1.0, 0.6 + 0.2 * len(common)), f"Both open to {label}"


def signal_location(v: PersonContext, t: PersonContext, mode: str):
    if t.location_visible and v.home_city and v.home_city == t.home_city:
        return 1.0, f"Both in {t.profile.get('home_city')}"
    if v.world_city_id and v.world_city_id == t.world_city_id:
        return 0.7, "In the same Alexander city right now"
    if t.location_visible and v.home_country and v.home_country == t.home_country:
        return 0.45, f"Both from {t.profile.get('home_country')}"
    return 0.0, None


def signal_age(v: PersonContext, t: PersonContext, mode: str):
    if v.age is None or t.age is None:
        return 0.0, None
    if mode == "DATE" and v.dating:
        ok = v.dating.get("age_min", 18) <= t.age <= v.dating.get("age_max", 99)
        return (1.0, None) if ok else (0.0, None)
    if not t.age_visible:
        return 0.0, None
    diff = abs(v.age - t.age)
    if diff <= 4:
        return 1.0, "Similar age"
    return (0.5, None) if diff <= 10 else (0.0, None)


def signal_lifestyle(v: PersonContext, t: PersonContext, mode: str):
    common = v.lifestyle & t.lifestyle
    if not common:
        return 0.0, None
    return min(1.0, len(common) / 3), f"Similar lifestyle: {', '.join(_pretty(common)[:2])}"


def signal_languages(v: PersonContext, t: PersonContext, mode: str):
    common = v.languages & t.languages
    if not common:
        return 0.0, None
    return 1.0, f"You both speak {_pretty(common)[0]}"


def signal_mutual_connections(v: PersonContext, t: PersonContext, mode: str):
    mutual = len(v.connections & t.connections)
    if not mutual:
        return 0.0, None
    return min(1.0, mutual / 3), f"{mutual} mutual connection{'s' if mutual != 1 else ''}"


def signal_profile_completeness(v: PersonContext, t: PersonContext, mode: str):
    return t.completeness / 100, None


SIGNALS = {
    "shared_interests": signal_shared_interests,
    "intent": signal_intent,
    "location": signal_location,
    "age": signal_age,
    "lifestyle": signal_lifestyle,
    "languages": signal_languages,
    "mutual_connections": signal_mutual_connections,
    "profile_completeness": signal_profile_completeness,
}


def label_for(score: int) -> str | None:
    if score >= 70:
        return "Strong match"
    if score >= 45:
        return "Good match"
    if score >= 20:
        return "Some things in common"
    return None


def compare(viewer: PersonContext, target: PersonContext, mode: str = "ALL") -> dict:
    total = 0.0
    signals, reasons = [], []
    for key, fn in SIGNALS.items():
        weight = config.MATCH_SIGNAL_WEIGHTS.get(key, 0)
        fraction, reason = fn(viewer, target, mode)
        points = round(weight * fraction, 1)
        total += points
        signals.append({"key": key, "weight": weight, "points": points})
        if reason:
            reasons.append(reason)
    score = int(round(min(100.0, total)))
    common = viewer.interests & target.interests
    shared_activities = sorted((viewer.activities & target.activities) |
                               (viewer.travel & target.travel))
    return {
        "score": score,
        "label": label_for(score),
        "reasons": reasons[:4],
        "signals": signals,
        "common_interests": _pretty(common)[:6],
        "shared_activities": _pretty(set(shared_activities))[:4],
        "mutual_connections": len(viewer.connections & target.connections),
        "method": "transparent_signals_v1",
    }


# ---------------------------------------------------------------------------
# Conversation starters derived from genuine overlap
# ---------------------------------------------------------------------------

STARTER_TEMPLATES = {
    "travel": "What's the best place you've travelled to?",
    "music": "What have you been listening to on repeat lately?",
    "movies": "What's a film you could watch again and again?",
    "books": "What's the last book you couldn't put down?",
    "food": "What's the best meal you've had this year?",
    "coffee": "Where would you take someone for the perfect coffee?",
    "fitness": "What does your ideal workout look like?",
    "football": "Which team do you support — and why?",
    "startups": "What would you build if you had a free year?",
    "technology": "What piece of tech changed the way you live?",
    "business": "What's the best business lesson you've learned?",
    "photography": "What's the favourite photo you've ever taken?",
    "art": "Which artist would you love to see live or in a gallery?",
    "gaming": "What game have you sunk the most hours into?",
    "hiking": "What's the most beautiful trail you've walked?",
    "cooking": "What's your signature dish?",
    "languages": "Which language would you learn next?",
    "pets": "Tell me about your pet — or the one you'd love to have.",
}
GENERIC_STARTERS = [
    "What does a perfect weekend look like for you?",
    "What's something you're excited about right now?",
    "Which city in the world would you love to explore next?",
]


def conversation_starters(common_interests: list[str], extra: list[str] | None = None) -> list[str]:
    out = []
    for interest in common_interests:
        template = STARTER_TEMPLATES.get(interest.lower())
        if template and template not in out:
            out.append(template)
    for line in extra or []:
        if line and line not in out:
            out.append(line)
    for line in GENERIC_STARTERS:
        if len(out) >= 4:
            break
        if line not in out:
            out.append(line)
    return out[:4]
