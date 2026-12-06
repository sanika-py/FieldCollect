# Step 4 live (public URL) auth / RBAC / tenant isolation / CSRF / lockout regression tests.
# Uses demo accounts from /app/backend/.env; never deletes app data (only login_attempts for the ghost email).
import os
import uuid

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

pytestmark = pytest.mark.usefixtures("live_db_lock")

FE_ENV = dotenv_values("/app/frontend/.env")
BE_ENV = dotenv_values("/app/backend/.env")
BASE_URL = FE_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api/v1"

CREDS = {
    "MANAGER": ("manager@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
    "AGENT": ("agent@demo.fieldcollect", BE_ENV["SEED_PASSWORD_AGENT"]),
    "ADMIN": ("admin@demo.fieldcollect", BE_ENV["SEED_PASSWORD_ADMIN"]),
    "MANAGER_B": ("manager.b@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
}
ALL_PASSWORDS = {v[1] for v in CREDS.values()}


def login(key):
    s = requests.Session()
    email, pw = CREDS[key]
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    assert r.status_code == 200, r.text
    return s, r


def refs(session):
    r = session.get(f"{API}/borrowers", timeout=30)
    assert r.status_code == 200
    return {b["borrower_ref"]: b["id"] for b in r.json()["items"]}


@pytest.fixture(scope="module")
def sessions():
    return {k: login(k)[0] for k in CREDS}


@pytest.fixture(scope="module")
def admin_ids(sessions):
    return refs(sessions["ADMIN"])


# --- Login / cookie / me / logout
@pytest.mark.parametrize("key,role", [("MANAGER", "MANAGER"), ("AGENT", "AGENT"), ("ADMIN", "ADMIN"), ("MANAGER_B", "MANAGER")])
def test_login_success_shape_and_cookie(key, role):
    s, r = login(key)
    body = r.json()
    assert set(body["user"].keys()) == {"id", "email", "full_name", "role", "organization_id"}
    assert body["user"]["role"] == role
    for pw in ALL_PASSWORDS:
        assert pw not in r.text
    assert "hash" not in r.text.lower() and "$2b$" not in r.text
    sc = r.headers.get("set-cookie", "")
    low = sc.lower()
    assert "fc_session=" in sc and "httponly" in low and "secure" in low and "max-age=28800" in low and "path=/" in low
    me = s.get(f"{API}/auth/me", timeout=30)
    assert me.status_code == 200 and me.json()["user"] == body["user"]


def test_wrong_password_and_unknown_email_identical():
    a = requests.post(f"{API}/auth/login", json={"email": "admin@demo.fieldcollect", "password": "wrong-pass"}, timeout=30)
    b = requests.post(f"{API}/auth/login", json={"email": f"nobody_{uuid.uuid4().hex[:6]}@demo.fieldcollect", "password": "wrong-pass"}, timeout=30)
    assert a.status_code == 401 and b.status_code == 401
    assert a.json() == b.json()
    assert a.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert "fc_session" not in a.headers.get("set-cookie", "")


def test_me_without_cookie_401():
    r = requests.get(f"{API}/auth/me", timeout=30)
    assert r.status_code == 401 and r.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_forged_token_401():
    r = requests.get(f"{API}/auth/me", cookies={"fc_session": "eyJhbGciOiJub25lIn0.eyJzdWIiOiJ4In0."}, timeout=30)
    assert r.status_code == 401


def test_logout_clears_cookie():
    s, _ = login("MANAGER")
    r = s.post(f"{API}/auth/logout", timeout=30)
    assert r.status_code == 200
    sc = r.headers.get("set-cookie", "").lower()
    assert "fc_session=" in sc and ("max-age=0" in sc or "expires=thu, 01 jan 1970" in sc)
    assert s.get(f"{API}/auth/me", timeout=30).status_code == 401


# --- Borrowers RBAC + tenant isolation
def test_agent_scope(sessions, admin_ids):
    agent = refs(sessions["AGENT"])
    assert sorted(agent) == ["BRW-001", "BRW-002", "BRW-003"]
    for ref in ("BRW-004", "BRW-005", "BRW-006"):
        r = sessions["AGENT"].get(f"{API}/borrowers/{admin_ids[ref]}", timeout=30)
        assert r.status_code == 404
    r = sessions["AGENT"].get(f"{API}/borrowers/{admin_ids['BRW-001']}", timeout=30)
    assert r.status_code == 200 and r.json()["profile"]["borrower_ref"] == "BRW-001"


def test_manager_admin_see_six(sessions, admin_ids):
    assert len(admin_ids) == 6
    assert sorted(refs(sessions["MANAGER"])) == sorted(admin_ids)


def test_cross_tenant(sessions, admin_ids):
    b = refs(sessions["MANAGER_B"])
    assert list(b) == ["BRW-B01"]
    bid = b["BRW-B01"]
    for k in ("MANAGER", "AGENT", "ADMIN"):
        assert sessions[k].get(f"{API}/borrowers/{bid}", timeout=30).status_code == 404
    for ref, i in admin_ids.items():
        assert sessions["MANAGER_B"].get(f"{API}/borrowers/{i}", timeout=30).status_code == 404


def test_org_id_query_param_ignored(sessions):
    org_a = sessions["MANAGER"].get(f"{API}/auth/me", timeout=30).json()["user"]["organization_id"]
    org_b = sessions["MANAGER_B"].get(f"{API}/auth/me", timeout=30).json()["user"]["organization_id"]
    r = sessions["MANAGER_B"].get(f"{API}/borrowers", params={"organization_id": org_a}, timeout=30)
    assert [x["borrower_ref"] for x in r.json()["items"]] == ["BRW-B01"]
    r = sessions["AGENT"].get(f"{API}/borrowers", params={"organization_id": org_b, "assigned_agent_id": "x"}, timeout=30)
    assert sorted(x["borrower_ref"] for x in r.json()["items"]) == ["BRW-001", "BRW-002", "BRW-003"]


# --- Admin seed reset
def test_seed_reset_rbac(sessions):
    assert requests.post(f"{API}/admin/seed/reset", timeout=30).status_code == 401
    assert sessions["AGENT"].post(f"{API}/admin/seed/reset", timeout=30).status_code == 403
    assert sessions["MANAGER"].post(f"{API}/admin/seed/reset", timeout=30).status_code == 403
    assert sessions["MANAGER_B"].post(f"{API}/admin/seed/reset", timeout=30).status_code == 403
    r = sessions["ADMIN"].post(f"{API}/admin/seed/reset", timeout=60)
    assert r.status_code == 200, r.text
    print("RESET:", r.json())


def test_sessions_survive_reset(sessions):
    # deterministic ids => existing tokens still valid after reset
    for k in CREDS:
        assert sessions[k].get(f"{API}/auth/me", timeout=30).status_code == 200


# --- CSRF / CORS
@pytest.mark.parametrize("path", ["/auth/login", "/auth/logout", "/admin/seed/reset"])
def test_csrf_cross_site_blocked(path):
    r = requests.post(f"{API}{path}", headers={"Sec-Fetch-Site": "cross-site"}, json={}, timeout=30)
    assert r.status_code == 403 and r.json()["error"]["code"] == "CSRF_BLOCKED"


def test_csrf_same_origin_allowed():
    r = requests.post(f"{API}/auth/logout", headers={"Sec-Fetch-Site": "same-origin"}, timeout=30)
    assert r.status_code == 200


def test_cors_preflight_no_credentials():
    r = requests.options(f"{API}/auth/login", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"}, timeout=30)
    print("PREFLIGHT", r.status_code, dict(r.headers))
    assert r.headers.get("access-control-allow-credentials", "").lower() != "true"


def test_cors_simple_get_no_credentials(sessions):
    r = sessions["MANAGER"].get(f"{API}/auth/me", headers={"Origin": "https://evil.example"}, timeout=30)
    assert r.headers.get("access-control-allow-credentials", "").lower() != "true"


# --- Lockout using ghost email
def test_lockout_ghost():
    email = f"ghost_{uuid.uuid4().hex[:6]}@demo.fieldcollect"
    codes = [requests.post(f"{API}/auth/login", json={"email": email, "password": "bad"}, timeout=30).status_code for _ in range(5)]
    assert codes == [401] * 5
    r = requests.post(f"{API}/auth/login", json={"email": email.upper(), "password": "bad"}, timeout=30)
    assert r.status_code == 429 and r.json()["error"]["code"] == "ACCOUNT_LOCKED"
    MongoClient(BE_ENV["MONGO_URL"])[BE_ENV["DB_NAME"]].login_attempts.delete_many({"email": email})


# --- Audit rows (read only)
def test_audit_rows():
    db = MongoClient(BE_ENV["MONGO_URL"])[BE_ENV["DB_NAME"]]
    users = {u["id"]: u for u in db.users.find({}, {"_id": 0})}
    for action in ("LOGIN_SUCCESS", "LOGIN_FAILED", "LOGOUT", "SEED_RESET"):
        rows = list(db.audit_logs.find({"event_type": action}, {"_id": 0}).limit(200))
        assert rows, action
    orgs = {r["organization_id"] for r in db.audit_logs.find({"event_type": "SEED_RESET"})}
    assert len(orgs) >= 2
    for r in db.audit_logs.find({"event_type": {"$in": ["LOGIN_SUCCESS", "LOGIN_FAILED", "LOGOUT"]}}, {"_id": 0}):
        assert r.get("stage") == "ACCESS"
        u = users[r["actor"]["user_id"]]
        assert r["organization_id"] == u["organization_id"]
        assert r["actor"]["role"] == u["role"]
    text = str(list(db.audit_logs.find({}, {"_id": 0})))
    for pw in ALL_PASSWORDS:
        assert pw not in text
    assert "$2b$" not in text
