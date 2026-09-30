"""Approximate, privacy-safe location resolution.

People type a general city / country. We resolve that text against a small
city-level directory (`config.LOCATION_DIRECTORY`) to get a region and an
approximate *city centre*. Distances are always city-centre to city-centre —
a person's precise address or live position is never stored or used.
"""
import math

from .. import config


def _norm(value: str | None) -> str:
    return (value or "").strip().lower()


_CITY_INDEX: dict[str, dict] = {}
_COUNTRY_INDEX: dict[str, str] = {}
for _country in config.LOCATION_DIRECTORY:
    _COUNTRY_INDEX[_norm(_country["country"])] = _country["country"]
    for alias in _country.get("aliases", []):
        _COUNTRY_INDEX[_norm(alias)] = _country["country"]
    for _region in _country["regions"]:
        for name, lat, lng, aliases in _region["cities"]:
            entry = {"city": name, "region": _region["region"], "country": _country["country"],
                     "lat": lat, "lng": lng}
            for key in [name, *aliases]:
                _CITY_INDEX[_norm(key)] = entry


def resolve_city(city: str | None) -> dict | None:
    return _CITY_INDEX.get(_norm(city))


def canonical_country(country: str | None) -> str | None:
    if not country:
        return None
    return _COUNTRY_INDEX.get(_norm(country), country.strip())


def resolve(profile: dict) -> dict:
    """{city, region, country, lat, lng} — lat/lng are the city centre, or None."""
    entry = resolve_city(profile.get("home_city"))
    country = canonical_country(profile.get("home_country")) or (entry or {}).get("country")
    region = profile.get("home_region") or (entry or {}).get("region")
    return {
        "city": (entry or {}).get("city") or (profile.get("home_city") or None),
        "region": region,
        "country": country,
        "lat": (entry or {}).get("lat"),
        "lng": (entry or {}).get("lng"),
    }


def distance_km(a: dict | None, b: dict | None) -> float | None:
    if not a or not b or a.get("lat") is None or b.get("lat") is None:
        return None
    lat1, lng1, lat2, lng2 = map(math.radians, (a["lat"], a["lng"], b["lat"], b["lng"]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + \
        math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(h)), 1)


def distance_band(km: float | None) -> str | None:
    """Coarse, human label — never an exact figure."""
    if km is None:
        return None
    if km < 25:
        return "Same city"
    if km < 50:
        return "Under 50 km"
    if km < 100:
        return "Under 100 km"
    if km < 300:
        return "Under 300 km"
    return None


def directory() -> list[dict]:
    return [{"country": c["country"],
             "regions": [{"region": r["region"], "cities": [x[0] for x in r["cities"]]}
                         for r in c["regions"]]}
            for c in config.LOCATION_DIRECTORY]
