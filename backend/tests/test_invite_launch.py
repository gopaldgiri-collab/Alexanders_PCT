"""Launch-readiness pass for Alexanders.life invite/share/insights.

Covers backend portions of tasks A, B, C, D, E, F from the review request.
"""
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

TESTER_EMAIL = "tester@alexanders.life"
TESTER_PW = "Tester!2345"
INVITE_CODE = "DJ4B4WGA"
INVITER_ALEX_ID = "Alexander_A_111"


@pytest.fixture(scope="module")
def tester():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login",
               json={"email": TESTER_EMAIL, "password": TESTER_PW}, timeout=30)
    assert r.status_code == 200, f"tester login: {r.status_code} {r.text[:300]}"
    return s


@pytest.fixture(scope="module")
def invitee():
    """Register ONE new invited user and complete onboarding via /join/<code>."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"invitee_{int(time.time())}_{uuid.uuid4().hex[:6]}@example.com"
    pw = "Invite!2345"
    r = s.post(f"{BASE_URL}/api/auth/register", json={
        "email": email, "password": pw, "display_name": "Invitee Tester"
    }, timeout=30)
    assert r.status_code in (200, 201), f"register: {r.status_code} {r.text}"

    # Claim invite (this is what /register?invite=CODE flow does)
    r = s.post(f"{BASE_URL}/api/invites/claim", json={"code": INVITE_CODE})
    assert r.status_code == 200, f"claim: {r.status_code} {r.text}"
    assert r.json().get("claimed") is True, f"claimed not true: {r.text}"

    # Onboarding
    s.post(f"{BASE_URL}/api/onboarding/start", json={})
    r = s.post(f"{BASE_URL}/api/onboarding/people", json={
        "birth_date": "1995-05-15",
        "home_city": "Pune",
        "home_country": "India",
        "interests": ["Cricket", "Travel", "Coffee"],
        "looking_for": ["FRIENDSHIP", "TRAVEL"],
    })
    assert r.status_code == 200, r.text
    r = s.post(f"{BASE_URL}/api/onboarding/avatar",
               json={"source": "PRESET", "preset_id": "aurelia"})
    assert r.status_code == 200, r.text
    r = s.post(f"{BASE_URL}/api/onboarding/complete", json={})
    assert r.status_code == 200, r.text
    return {"session": s, "email": email}


# ---------- A. Invite share tracking ----------

class TestAShare:
    def test_share_records_and_reflects_in_insights(self, tester):
        # baseline insights
        r0 = tester.get(f"{BASE_URL}/api/invites/admin/insights?days=7")
        assert r0.status_code == 200, r0.text
        before = r0.json()["totals"].get("shared", 0)

        # Record shared event (what invite-copy button triggers)
        r = tester.post(f"{BASE_URL}/api/invites/shared", json={"channel": "copy"})
        assert r.status_code == 200, r.text
        assert r.json().get("ok") is True

        r1 = tester.get(f"{BASE_URL}/api/invites/admin/insights?days=7")
        assert r1.status_code == 200, r1.text
        after = r1.json()["totals"].get("shared", 0)
        assert after >= before + 1, f"shared not incremented: {before} -> {after}"
        # No identities in insights payload
        blob = r1.text
        assert "email" not in blob.lower() or "@" not in blob, "insights leaks email"
        assert "user_id" not in blob and "alexander_id" not in blob, "insights leaks ids"


# ---------- B. Invite welcome + first discovery ----------

class TestBInviteWelcome:
    def test_public_invite_payload_privacy(self):
        r = requests.get(f"{BASE_URL}/api/public/invites/{INVITE_CODE}", timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("valid") is True
        assert data.get("code") == INVITE_CODE
        inviter = data.get("inviter") or {}
        assert inviter.get("alexander_id") == INVITER_ALEX_ID, f"inviter mismatch: {inviter}"
        # No email/phone/user id leakage
        keys = set(data.keys())
        assert keys <= {"valid", "code", "inviter"}, f"extra keys: {keys}"
        inv_keys = set(inviter.keys())
        assert inv_keys == {"alexander_id"}, f"inviter extra keys: {inv_keys}"

    def test_invitee_welcome_and_first_discovery(self, tester, invitee):
        s = invitee["session"]

        # Welcome should be shown with inviter Alexander_A_111
        r = s.get(f"{BASE_URL}/api/invites/welcome")
        assert r.status_code == 200, r.text
        w = r.json()
        assert w.get("show") is True, f"welcome not shown: {w}"
        assert (w.get("inviter") or {}).get("alexander_id") == INVITER_ALEX_ID

        # Ensure NO auto-connection / match / message was created for invitee -> inviter
        # Check connections list (social endpoint)
        r = s.get(f"{BASE_URL}/api/connections")
        if r.status_code == 200:
            conns = r.json()
            items = conns if isinstance(conns, list) else (conns.get("items") or conns.get("connections") or [])
            for c in items:
                assert INVITER_ALEX_ID not in str(c), f"auto connection created: {c}"

        # Hit /discover to trigger first_discovery
        r = s.get(f"{BASE_URL}/api/discover")
        assert r.status_code == 200, r.text

        # Give backend a moment
        time.sleep(1)

        # As tester (admin), check totals
        r = tester.get(f"{BASE_URL}/api/invites/admin/insights?days=7")
        assert r.status_code == 200
        totals = r.json()["totals"]
        assert totals.get("onboarded", 0) >= 1, f"onboarded not >=1: {totals}"
        assert totals.get("first_discovery", 0) >= 1, f"first_discovery not >=1: {totals}"
        assert totals.get("signup_completed", 0) >= 1


# ---------- C. Invite privacy (private tester profile) ----------

class TestCPrivacy:
    def test_private_profile_hides_inviter(self, tester):
        # Save current setting then flip to private
        r = tester.get(f"{BASE_URL}/api/settings")
        assert r.status_code == 200
        original = r.json().get("privacy", {})

        try:
            r = tester.put(f"{BASE_URL}/api/settings",
                           json={"profile_visibility": "PRIVATE"})
            assert r.status_code == 200, r.text

            # Public invite endpoint should now return inviter null
            r = requests.get(f"{BASE_URL}/api/public/invites/{INVITE_CODE}", timeout=30)
            assert r.status_code == 200
            data = r.json()
            assert data.get("valid") is True
            assert data.get("inviter") is None, f"inviter leaked when private: {data}"
        finally:
            # Restore to PUBLIC
            restore = {"profile_visibility": "PUBLIC",
                       "profile_public": True,
                       "discoverable": True}
            r = tester.put(f"{BASE_URL}/api/settings", json=restore)
            assert r.status_code == 200, f"restore failed: {r.text}"
            # confirm restored
            r = requests.get(f"{BASE_URL}/api/public/invites/{INVITE_CODE}", timeout=30)
            assert (r.json().get("inviter") or {}).get("alexander_id") == INVITER_ALEX_ID


# ---------- D. Experience share ----------

@pytest.fixture(scope="module")
def public_experience(tester):
    from datetime import datetime, timedelta, timezone
    starts = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    payload = {
        "title": f"TEST Launch Coffee {uuid.uuid4().hex[:6]}",
        "category": "COFFEE",
        "description": "A friendly meetup for testing share.",
        "visibility": "PUBLIC",
        "looking_for_company": True,
        "starts_at": starts,
        "duration_minutes": 60,
        "capacity": 4,
    }
    r = tester.post(f"{BASE_URL}/api/experiences", json=payload)
    assert r.status_code in (200, 201), f"create experience: {r.status_code} {r.text}"
    data = r.json()
    eid = data.get("experience_id") or data.get("id") or data.get("_id") or \
        (data.get("experience") or {}).get("experience_id")
    assert eid, f"no experience id in response: {data}"
    return {"id": eid, "title": payload["title"]}


class TestDExperienceShare:
    def test_public_experience_endpoint(self, public_experience):
        eid = public_experience["id"]
        r = requests.get(f"{BASE_URL}/api/public/experience/{eid}", timeout=30)
        assert r.status_code == 200, r.text
        e = r.json()
        assert e.get("title") == public_experience["title"]
        # host is public inviter of tester -> should show Alexander id, no participants
        host = e.get("host") or {}
        assert host.get("alexander_id") == INVITER_ALEX_ID, f"host: {host}"
        # no participant/member identities
        assert "participants" not in e or not e["participants"]
        assert "email" not in r.text.lower()

    def test_experience_share_html(self, public_experience):
        eid = public_experience["id"]
        r = requests.get(f"{BASE_URL}/api/public/share/experience/{eid}", timeout=30)
        assert r.status_code == 200, r.text[:300]
        body = r.text
        assert "og:title" in body
        assert public_experience["title"] in body, "experience title missing in og HTML"


# ---------- E. City share ----------

class TestECityShare:
    def test_city_share_html_pune(self):
        r = requests.get(f"{BASE_URL}/api/public/share/city/pune", timeout=30)
        assert r.status_code == 200, r.text[:200]
        body = r.text
        assert "og:title" in body
        assert "People &amp; Experiences in Pune | Alexanders.life" in body \
            or "People & Experiences in Pune | Alexanders.life" in body, \
            f"title missing: {body[:500]}"


# ---------- F. Admin insights privacy + non-admin 403 ----------

class TestFAdminInsights:
    @pytest.mark.parametrize("days", [7, 30, 90])
    def test_ranges(self, tester, days):
        r = tester.get(f"{BASE_URL}/api/invites/admin/insights?days={days}")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("days") == days
        assert "series" in data and "totals" in data and "funnel" in data
        assert len(data["series"]) == days
        # No identity fields leaked
        blob = r.text
        assert "email" not in blob.lower()
        assert "alexander_id" not in blob
        assert "user_id" not in blob
        # Funnel must include shared and first_discovery
        assert "shared" in data["funnel"] and "first_discovery" in data["funnel"]

    def test_non_admin_forbidden(self, invitee):
        s = invitee["session"]
        r = s.get(f"{BASE_URL}/api/invites/admin/insights?days=7")
        assert r.status_code == 403, f"expected 403, got {r.status_code} {r.text[:200]}"
