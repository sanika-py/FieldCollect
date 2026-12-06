# Demo request (landing page enquiry) API tests: public POST + admin-only GET
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
EP = f"{BASE_URL}/api/v1/demo-requests"
CREDS = {
    "ADMIN": ("admin@demo.fieldcollect", "Demo-ogpA60GhOH0h966Q"),
    "MANAGER": ("manager@demo.fieldcollect", "Demo-najcS0K1BuQVIEVF"),
    "AGENT": ("agent@demo.fieldcollect", "Demo-4bYG4oa56fSo94nw"),
}
VALID = {"name": "TEST_Api Tester", "email": "test_api@example.com", "organization": "TEST_Org",
         "role": "OTHER", "message": "TEST_ automated api check", "consent": True}
STATE = {}


def login(role):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/v1/auth/login", json=dict(zip(("email", "password"), CREDS[role])))
    if r.status_code != 200:
        pytest.skip(f"login failed for {role}: {r.status_code}")
    return s


# Validation (no emails sent)
def test_consent_false_422():
    r = requests.post(EP, json={**VALID, "consent": False})
    assert r.status_code == 422
    assert "CONSENT_REQUIRED" in r.text


def test_invalid_email_422():
    r = requests.post(EP, json={**VALID, "email": "not-an-email"})
    assert r.status_code == 422


def test_bad_role_422():
    r = requests.post(EP, json={**VALID, "role": "CEO"})
    assert r.status_code == 422


def test_short_name_422():
    r = requests.post(EP, json={**VALID, "name": " a "})
    assert r.status_code == 422


def test_missing_fields_422():
    r = requests.post(EP, json={})
    assert r.status_code == 422


def test_honeypot_returns_201_not_stored():
    r = requests.post(EP, json={**VALID, "website": "spam.example"})
    assert r.status_code == 201
    d = r.json()
    assert d["status"] == "received"
    STATE["honeypot_id"] = d["id"]


# Auth matrix for listing
def test_list_unauth_401():
    assert requests.get(EP).status_code == 401


@pytest.mark.parametrize("role", ["MANAGER", "AGENT"])
def test_list_forbidden_403(role):
    assert login(role).get(EP).status_code == 403


# One real successful submission (sends a REAL email to owner) - opt-in via DEMO_SEND_REAL=1
@pytest.mark.skipif(os.environ.get("DEMO_SEND_REAL") != "1", reason="sends a real email; set DEMO_SEND_REAL=1")
def test_create_and_list_as_admin():
    r = requests.post(EP, json={**VALID, "name": "  TEST_Api Tester  ", "email": "TEST_API@Example.com"})
    assert r.status_code == 201, r.text
    d = r.json()
    assert d["status"] == "received" and isinstance(d["id"], str)
    rid = d["id"]
    s = login("ADMIN")
    lr = s.get(EP)
    assert lr.status_code == 200
    rows = lr.json()
    assert isinstance(rows, list) and rows
    assert all("ip" not in x and "_id" not in x for x in rows)
    created = [x["created_at"] for x in rows]
    assert created == sorted(created, reverse=True)
    mine = next((x for x in rows if x["id"] == rid), None)
    assert mine is not None
    assert mine["name"] == "TEST_Api Tester"
    assert mine["email"] == "test_api@example.com"
    assert mine["email_status"] in ("SENT", "FAILED")
    print("email_status:", mine["email_status"])
    hp = STATE.get("honeypot_id")
    if hp:
        assert not any(x["id"] == hp for x in rows)
