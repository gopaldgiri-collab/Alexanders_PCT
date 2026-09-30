"""Daily discovery — healthy reasons to come back, without dark patterns.

A small, finite daily set (never an infinite feed): today's question, a few
people, one experience, one place, one conversation starter and the weekly
theme. Everything is rules-based and derived from real, visible data — no
fabricated activity, and demo members stay labelled as demo members.
"""
import random
from datetime import datetime, timezone

from .. import config
from ..db import db
from ..errors import invalid_request
from ..models import DailyAnswer, utcnow_iso
from . import discovery_service, matching_service, profile_service

TODAYS_PEOPLE = 5


def today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def question_for(day: str) -> dict:
    ordinal = datetime.strptime(day, "%Y-%m-%d").date().toordinal()
    return config.DAILY_QUESTIONS[ordinal % len(config.DAILY_QUESTIONS)]


def theme_for(day: str) -> dict:
    week = datetime.strptime(day, "%Y-%m-%d").date().isocalendar()[1]
    return config.WEEKLY_THEMES[week % len(config.WEEKLY_THEMES)]


def public_question() -> dict:
    day = today()
    q = question_for(day)
    return {"day": day, "key": q["key"], "question": q["question"], "choices": q["choices"],
            "theme": theme_for(day)}


async def answer(user_id: str, text: str, show_on_profile: bool = True) -> dict:
    day = today()
    q = question_for(day)
    cleaned = profile_service.clean_text(text, config.DAILY_ANSWER_MAX_LENGTH)
    if not cleaned:
        raise invalid_request("Write a short answer.")
    doc = DailyAnswer(user_id=user_id, day=day, question_key=q["key"], answer=cleaned,
                      show_on_profile=bool(show_on_profile)).to_mongo()
    doc.pop("_id", None)
    doc.pop("created_at", None)
    await db.daily_answers.update_one(
        {"user_id": user_id, "day": day},
        {"$set": {**doc, "updated_at": utcnow_iso()},
         "$setOnInsert": {"_id": DailyAnswer(user_id=user_id, day=day, question_key=q["key"],
                                             answer=cleaned).id, "created_at": utcnow_iso()}},
        upsert=True,
    )
    return await question_state(user_id)


async def _distribution(day: str, key: str) -> list[dict]:
    """Aggregate counts only — never who answered what."""
    rows = [r async for r in db.daily_answers.aggregate([
        {"$match": {"day": day, "question_key": key}},
        {"$group": {"_id": {"$toLower": "$answer"}, "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 8},
    ])]
    return [{"answer": r["_id"].title() if r["_id"] else "", "count": r["count"]} for r in rows]


async def question_state(user_id: str) -> dict:
    base = public_question()
    mine = await db.daily_answers.find_one({"user_id": user_id, "day": base["day"],
                                            "question_key": base["key"]})
    base.update({
        "my_answer": (mine or {}).get("answer"),
        "show_on_profile": (mine or {}).get("show_on_profile", True),
        "answers_today": await db.daily_answers.count_documents({"day": base["day"],
                                                                 "question_key": base["key"]}),
        "distribution": await _distribution(base["day"], base["key"]) if mine else [],
    })
    return base


async def recent_public_answer(user_id: str) -> dict | None:
    """The person's latest daily answer they chose to show (last 7 days)."""
    doc = await db.daily_answers.find_one(
        {"user_id": user_id, "show_on_profile": True}, sort=[("day", -1)])
    if not doc:
        return None
    try:
        age_days = (datetime.now(timezone.utc).date() -
                    datetime.strptime(doc["day"], "%Y-%m-%d").date()).days
    except ValueError:
        return None
    if age_days > 7:
        return None
    q = next((x for x in config.DAILY_QUESTIONS if x["key"] == doc.get("question_key")), None)
    return {"question": (q or {}).get("question"), "answer": doc.get("answer"), "day": doc["day"]}


async def daily(viewer_user_id: str) -> dict:
    """Today's finite set: people, question, experience, place, starter, theme."""
    from . import experience_service
    day = today()
    viewer, contexts, ranked = await discovery_service._ranked(viewer_user_id, "ALL")
    top = [uid for _, uid in ranked[:15]]
    rng = random.Random(f"{day}:{viewer_user_id}")
    rng.shuffle(top)
    people = []
    for uid in top[:TODAYS_PEOPLE]:
        card = await discovery_service.person_card(uid, viewer, contexts[uid])
        if card:
            people.append(card)

    theme = theme_for(day)
    theme_interests = {i.lower() for i in theme["interests"]}
    theme_people = sum(1 for _, uid in ranked if contexts[uid].interests & theme_interests)

    now = utcnow_iso()
    base = {"status": {"$in": ["OPEN", "FULL"]}, "starts_at": {"$gte": now}}
    experience = None
    if viewer.world_city_id:
        found = await experience_service._visible({**base, "city_id": viewer.world_city_id},
                                                  viewer_user_id, limit=1)
        experience = found[0] if found else None
    if not experience:
        found = await experience_service._visible(base, viewer_user_id, limit=1)
        experience = found[0] if found else None

    places = await db.places.find({}, {"name": 1, "place_type": 1, "city_id": 1}).sort("_id", 1) \
        .to_list(200)
    place = None
    if places:
        p = places[datetime.strptime(day, "%Y-%m-%d").date().toordinal() % len(places)]
        city = await db.cities.find_one({"_id": p.get("city_id")}, {"name": 1, "city_code": 1})
        place = {"place_id": p["_id"], "name": p.get("name"), "type": p.get("place_type"),
                 "city": (city or {}).get("name"), "city_id": p.get("city_id"),
                 "city_code": (city or {}).get("city_code")}

    starters = matching_service.GENERIC_STARTERS + list(matching_service.STARTER_TEMPLATES.values())
    starter = starters[datetime.strptime(day, "%Y-%m-%d").date().toordinal() % len(starters)]

    return {
        "day": day,
        "people": people,
        "question": await question_state(viewer_user_id),
        "experience": experience,
        "place": place,
        "conversation_starter": starter,
        "theme": {**theme, "people": theme_people},
        "note": "A small daily set chosen from shared interests, intentions and broad location. "
                "It refreshes tomorrow.",
    }
