"""Small smoke test for social-discovery upgrade (SMOKE 1-4)."""
import os
import time
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")


def _register(session, email, password="Smoke!Pass123"):
    return session.post(f"{BASE_URL}/api/auth/register", json={
        "email": email, "password": password, "display_name": "Smoke Tester"
    }, timeout=30)


@pytest.fixture(scope="module")
def user():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"smoke_{int(time.time())}_{uuid.uuid4().hex[:6]}@example.com"
    r = _register(s, email)
    assert r.status_code in (200, 201), f"register: {r.status_code} {r.text}"
    return {"email": email, "session": s}


@pytest.fixture(scope="module")
def tester_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={
        "email": "tester@alexanders.life", "password": "Tester!2345"
    }, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"tester login failed: {r.status_code} {r.text[:200]}")
    return s


# ---------- SMOKE 1: Onboarding + under-18 rejection ----------

class TestSmoke1Onboarding:
    def test_full_onboarding_flow(self, user):
        s = user["session"]
        r = s.post(f"{BASE_URL}/api/onboarding/start", json={})
        assert r.status_code in (200, 201), f"start: {r.status_code} {r.text}"

        r = s.post(f"{BASE_URL}/api/onboarding/people", json={
            "birth_date": "1995-05-15",
            "home_city": "Pune",
            "home_country": "India",
            "interests": ["Cricket", "Travel", "Coffee"],
            "looking_for": ["FRIENDSHIP", "TRAVEL"],
        })
        assert r.status_code == 200, f"people: {r.status_code} {r.text}"

        r = s.post(f"{BASE_URL}/api/onboarding/avatar", json={
            "source": "PRESET", "preset_id": "aurelia"
        })
        assert r.status_code == 200, f"avatar: {r.status_code} {r.text}"

        r = s.post(f"{BASE_URL}/api/onboarding/complete", json={})
        assert r.status_code == 200, f"complete: {r.status_code} {r.text}"

    def test_under_18_rejected(self):
        s = requests.Session()
        s.headers.update({"Content-Type": "application/json"})
        email = f"minor_{int(time.time())}_{uuid.uuid4().hex[:6]}@example.com"
        r = _register(s, email)
        assert r.status_code in (200, 201)
        s.post(f"{BASE_URL}/api/onboarding/start", json={})
        r = s.post(f"{BASE_URL}/api/onboarding/people", json={
            "birth_date": "2015-01-01",
            "home_city": "Pune", "home_country": "India",
            "interests": ["Cricket"], "looking_for": ["FRIENDSHIP"],
        })
        assert r.status_code in (400, 422), f"expected reject minor, got {r.status_code} {r.text}"


# ---------- SMOKE 2: profile patch, discover filters, daily ----------

class TestSmoke2Discover:
    def test_patch_people_me(self, user):
        s = user["session"]
        r = s.patch(f"{BASE_URL}/api/people/me", json={
            "prompts": [{"key": "PERFECT_DAY", "answer": "Coffee and cricket"}],
            "quick_answers": [
                {"key": "COFFEE_OR_CHAI", "answer": "Chai"},
                {"key": "TOTALLY_UNKNOWN_KEY", "answer": "should_drop"},
            ],
            "want_to_visit": ["Japan"],
        })
        assert r.status_code == 200, f"patch: {r.status_code} {r.text}"
        data = r.json()
        # unknown quick answer key should be dropped
        qa_keys = {q.get("key") for q in (data.get("quick_answers") or [])}
        assert "TOTALLY_UNKNOWN_KEY" not in qa_keys, f"unknown key not dropped: {qa_keys}"

    @pytest.mark.parametrize("qs", [
        "distance=SAME_COUNTRY",
        "city=Mumbai",
        "country=UAE",
        "destination=japan",
        "distance=WITHIN_100",
    ])
    def test_discover_people_filters(self, user, qs):
        r = user["session"].get(f"{BASE_URL}/api/discover/people?{qs}")
        assert r.status_code == 200, f"{qs} -> {r.status_code} {r.text[:200]}"

    def test_discover_sections(self, user):
        r = user["session"].get(f"{BASE_URL}/api/discover")
        assert r.status_code == 200
        data = r.json()
        # accept either "sections" key list or flat dict with named sections
        text = str(data).lower()
        assert "friendship" in text or "activity" in text or "same_books" in text, f"no expected sections: {list(data.keys()) if isinstance(data, dict) else type(data)}"

    def test_discover_daily(self, user):
        r = user["session"].get(f"{BASE_URL}/api/discover/daily")
        assert r.status_code == 200, r.text
        data = r.json()
        people = data.get("people") or []
        assert len(people) <= 5, f"daily people > 5: {len(people)}"
        assert "question" in data
        assert "theme" in data

    def test_discover_daily_answer(self, user):
        r = user["session"].post(f"{BASE_URL}/api/discover/daily/answer", json={"answer": "Cricket"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("my_answer") == "Cricket" or (isinstance(data.get("my_answer"), dict) and data["my_answer"].get("answer") == "Cricket"), f"no my_answer: {data}"


# ---------- SMOKE 3: demo members interaction blocked ----------

class TestSmoke3Demo:
    def test_demo_interaction_blocked(self, user):
        s = user["session"]
        # find a demo user via discover
        r = s.get(f"{BASE_URL}/api/discover/people")
        assert r.status_code == 200
        data = r.json()
        # normalize to list of people dicts
        items = data if isinstance(data, list) else (data.get("people") or data.get("items") or [])
        demo = None
        for p in items:
            if p.get("is_demo"):
                demo = p
                break
        if not demo:
            # try /api/discover sections
            r2 = s.get(f"{BASE_URL}/api/discover")
            def walk(o):
                if isinstance(o, dict):
                    if o.get("is_demo"):
                        return o
                    for v in o.values():
                        w = walk(v)
                        if w: return w
                elif isinstance(o, list):
                    for v in o:
                        w = walk(v)
                        if w: return w
                return None
            demo = walk(r2.json())
        assert demo, "no demo user surfaced in discover"
        demo_id = demo.get("alexander_id") or demo.get("id") or demo.get("person_id")
        assert demo_id, f"no id on demo: {demo}"

        # try to express interest
        r = s.post(f"{BASE_URL}/api/matches", json={"alexander_id": demo_id})
        assert r.status_code == 403, f"expected 403, got {r.status_code} {r.text}"
        body = r.text
        assert "INTERACTION_NOT_ALLOWED" in body or "not_allowed" in body.lower() or "demo" in body.lower(), f"error code missing: {body}"

        # GET /api/people/{demo}
        r = s.get(f"{BASE_URL}/api/people/{demo_id}")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("is_demo") is True, f"is_demo not true: {data.get('is_demo')}"
        rel = data.get("relationship") or {}
        assert rel.get("can_message") is False, f"can_message not false: {rel}"


# ---------- SMOKE 4: public endpoints (no auth) ----------

class TestSmoke4Public:
    def test_public_city_pune(self):
        r = requests.get(f"{BASE_URL}/api/public/city/pune", timeout=30)
        assert r.status_code == 200, r.text
        body = r.text
        assert "alexander_id" not in body, "public leaks alexander_id"
        assert "@" not in body or "email" not in body.lower(), "public may leak email"

    def test_public_interest(self):
        r = requests.get(f"{BASE_URL}/api/public/interest/cricket", timeout=30)
        assert r.status_code == 200, r.text
        assert "alexander_id" not in r.text

    def test_public_daily_question(self):
        r = requests.get(f"{BASE_URL}/api/public/daily-question", timeout=30)
        assert r.status_code == 200

    def test_public_cities(self):
        r = requests.get(f"{BASE_URL}/api/public/cities", timeout=30)
        assert r.status_code == 200

    def test_public_unknown_city_404(self):
        r = requests.get(f"{BASE_URL}/api/public/city/somenonsensecity_xyz", timeout=30)
        assert r.status_code == 404, f"expected 404 got {r.status_code}"

    def test_public_share_city_html(self):
        r = requests.get(f"{BASE_URL}/api/public/share/city/pune", timeout=30)
        assert r.status_code == 200, r.text[:200]
        assert "og:title" in r.text, "missing og:title in share HTML"
