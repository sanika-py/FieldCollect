# Step 9 final retest (iteration 11): live checks for /auth/session, /auth/me, audit actor redaction across orgs, auth regression.
import pytest
import requests
from dotenv import dotenv_values

FE_ENV = dotenv_values("/app/frontend/.env")
BE_ENV = dotenv_values("/app/backend/.env")
API = f"{FE_ENV['REACT_APP_BACKEND_URL'].rstrip('/')}/api/v1"
CREDS = {
    "MANAGER": ("manager@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
    "AGENT": ("agent@demo.fieldcollect", BE_ENV["SEED_PASSWORD_AGENT"]),
    "ADMIN": ("admin@demo.fieldcollect", BE_ENV["SEED_PASSWORD_ADMIN"]),
    "MANAGER_B": ("manager.b@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
}


def _login(key):
    s = requests.Session()
    email, pw = CREDS[key]
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed for {key}: {r.status_code}")
    return s


@pytest.fixture(scope="module")
def s():
    return {k: _login(k) for k in CREDS}


def _me(sess):
    r = sess.get(f"{API}/auth/me", timeout=30)
    assert r.status_code == 200
    return r.json()["user"]


def _all_audit(sess, **params):
    items, skip = [], 0
    while True:
        r = sess.get(f"{API}/audit", params={"limit": 100, "skip": skip, **params}, timeout=30)
        assert r.status_code == 200, r.text
        page = r.json()["items"]
        items += page
        if len(page) < 100:
            return items
        skip += 100


# Auth: session probe and /me while signed out
def test_session_signed_out_returns_null():
    r = requests.get(f"{API}/auth/session", timeout=30)
    assert r.status_code == 200
    assert r.json() == {"user": None}


def test_me_signed_out_is_401():
    r = requests.get(f"{API}/auth/me", timeout=30)
    assert r.status_code == 401


def test_session_with_garbage_cookie_returns_null():
    r = requests.get(f"{API}/auth/session", cookies={"fc_session": "garbage"}, timeout=30)
    assert r.status_code == 200 and r.json() == {"user": None}


# Auth: each role signs in; session and me agree
@pytest.mark.parametrize("key,role", [("MANAGER", "MANAGER"), ("AGENT", "AGENT"), ("ADMIN", "ADMIN"), ("MANAGER_B", "MANAGER")])
def test_login_session_me_per_role(s, key, role):
    sess = s[key]
    me = _me(sess)
    ses = sess.get(f"{API}/auth/session", timeout=30).json()["user"]
    assert me["role"] == role and ses["id"] == me["id"] and ses["email"] == CREDS[key][0]


def test_wrong_password_is_401_with_message():
    r = requests.post(f"{API}/auth/login", json={"email": "ghost9@demo.fieldcollect", "password": "nope"}, timeout=30)
    assert r.status_code == 401
    assert r.text


def test_logout_then_session_null():
    sess = _login("AGENT")
    assert sess.post(f"{API}/auth/logout", timeout=30).status_code == 200
    assert sess.get(f"{API}/auth/session", timeout=30).json() == {"user": None}
    assert sess.get(f"{API}/auth/me", timeout=30).status_code == 401


# Role guards on API: agent cannot read audit or dashboard
def test_agent_forbidden_audit_and_dashboard(s):
    assert s["AGENT"].get(f"{API}/audit", timeout=30).status_code in (403, 401)
    assert s["AGENT"].get(f"{API}/dashboard/summary", timeout=30).status_code in (403, 401)


# Audit redaction: org B never sees org A actors or org A organization id
def test_org_b_audit_redacts_foreign_actors(s):
    b_users = {u["id"] for u in s["MANAGER_B"].get(f"{API}/audit/filters", timeout=30).json()["actors"]}
    a_admin = _me(s["ADMIN"])["id"]
    a_org = _me(s["ADMIN"])["organization_id"]
    items = _all_audit(s["MANAGER_B"])
    assert items
    bad = [i for i in items if i["actor_id"] not in b_users and i["actor_id"] != "system"]
    assert not bad, bad[:3]
    for i in items:
        if i["actor_id"] == "system":
            assert i["actor_name"] == "System" and i["actor_role"] == "SYSTEM"
    blob = str(items)
    assert a_admin not in blob
    assert a_org not in blob


def test_org_b_audit_first_page_limit_100(s):
    r = s["MANAGER_B"].get(f"{API}/audit", params={"limit": 100}, timeout=30)
    assert r.status_code == 200
    assert all(i["actor_id"] != _me(s["ADMIN"])["id"] for i in r.json()["items"])


def test_org_a_audit_shows_real_names(s):
    items = _all_audit(s["MANAGER"])
    names = {i["actor_name"] for i in items}
    assert any(n and n.startswith("Demo") for n in names), names
    a_ids = {u["id"] for u in s["MANAGER"].get(f"{API}/audit/filters", timeout=30).json()["actors"]}
    assert all(i["actor_id"] in a_ids or i["actor_id"] == "system" for i in items)
