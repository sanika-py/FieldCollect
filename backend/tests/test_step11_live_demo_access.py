# Step 11 (iteration 20): live checks for hackathon demo role-selection access (/auth/demo-access) + original password auth intact.
import pytest
import requests
from dotenv import dotenv_values

FE_ENV = dotenv_values("/app/frontend/.env")
BE_ENV = dotenv_values("/app/backend/.env")
API = f"{FE_ENV['REACT_APP_BACKEND_URL'].rstrip('/')}/api/v1"
EMAILS = {"ADMIN": "admin@demo.fieldcollect", "MANAGER": "manager@demo.fieldcollect", "AGENT": "agent@demo.fieldcollect"}
PW = {"ADMIN": BE_ENV["SEED_PASSWORD_ADMIN"], "MANAGER": BE_ENV["SEED_PASSWORD_MANAGER"], "AGENT": BE_ENV["SEED_PASSWORD_AGENT"]}


def _demo(role):
    s = requests.Session()
    r = s.post(f"{API}/auth/demo-access", json={"role": role}, timeout=30)
    return s, r


# Demo access status
def test_demo_access_status_enabled():
    r = requests.get(f"{API}/auth/demo-access", timeout=30)
    assert r.status_code == 200
    assert r.json() == {"enabled": True}


# Demo access per role: user payload, cookie, /me, /session
@pytest.mark.parametrize("role", ["ADMIN", "MANAGER", "AGENT"])
def test_demo_access_role(role):
    s, r = _demo(role)
    assert r.status_code == 200, r.text
    u = r.json()["user"]
    assert u["role"] == role and u["email"] == EMAILS[role]
    assert set(u.keys()) == {"id", "email", "full_name", "role", "organization_id"}
    assert "fc_session" in s.cookies
    sc = r.headers.get("set-cookie", "").lower()
    assert "httponly" in sc
    me = s.get(f"{API}/auth/me", timeout=30)
    assert me.status_code == 200 and me.json()["user"]["role"] == role and me.json()["user"]["id"] == u["id"]
    sess = s.get(f"{API}/auth/session", timeout=30)
    assert sess.json()["user"]["role"] == role


# Validation of role values
@pytest.mark.parametrize("payload", [{"role": "SUPERUSER"}, {"role": "admin"}, {}, {"role": None}, {"role": "MANAGER", "email": "manager.b@demo.fieldcollect"}])
def test_demo_access_invalid(payload):
    r = requests.post(f"{API}/auth/demo-access", json=payload, timeout=30)
    if payload.get("email"):
        # extra field must be ignored: still Org A manager, never Org B
        assert r.status_code == 200 and r.json()["user"]["email"] == "manager@demo.fieldcollect"
    else:
        assert r.status_code == 422, r.text


# Original password auth intact
@pytest.mark.parametrize("role", ["ADMIN", "MANAGER", "AGENT"])
def test_password_login_still_works(role):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": EMAILS[role], "password": PW[role]}, timeout=30)
    assert r.status_code == 200 and r.json()["user"]["role"] == role


def test_password_login_wrong_password_rejected():
    r = requests.post(f"{API}/auth/login", json={"email": "nonexistent_TEST@demo.fieldcollect", "password": "x"}, timeout=30)
    assert r.status_code == 401


# Audit event DEMO_ACCESS written
def test_demo_access_audit_event():
    s, r = _demo("MANAGER")
    uid = r.json()["user"]["id"]
    a = s.get(f"{API}/audit", params={"event_type": "DEMO_ACCESS", "limit": 10}, timeout=30)
    assert a.status_code == 200, a.text
    body = a.json()
    items = body.get("items", body if isinstance(body, list) else [])
    assert items, body
    assert all(i.get("event_type") == "DEMO_ACCESS" for i in items)
    assert any(i.get("entity_id") == uid or (i.get("actor") or {}).get("id") == uid or i.get("actor_id") == uid for i in items), items[0]


# RBAC still enforced for demo sessions
def test_demo_agent_rbac():
    s, _ = _demo("AGENT")
    assert s.get(f"{API}/dashboard/summary", timeout=30).status_code == 403
    assert s.get(f"{API}/audit", timeout=30).status_code == 403
    assert s.get(f"{API}/borrowers", timeout=30).status_code == 200


def test_logout_clears_demo_session():
    s, _ = _demo("ADMIN")
    assert s.post(f"{API}/auth/logout", timeout=30).status_code == 200
    s.cookies.clear()
    assert s.get(f"{API}/auth/me", timeout=30).status_code == 401
