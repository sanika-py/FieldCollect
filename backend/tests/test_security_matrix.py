import json

import pytest

from app.core import config
from app.main import app
from tests.test_auth import BASE, CREDS, client, login, prepare

ANY = {"ADMIN", "MANAGER", "AGENT"}
MGR = {"MANAGER"}
FIELD = {"MANAGER", "AGENT"}
STAFF = {"ADMIN", "MANAGER"}
PUBLIC = {("GET", "/api/health"), ("POST", "/api/v1/auth/login"), ("POST", "/api/v1/auth/logout"), ("GET", "/api/v1/auth/session"),
          ("GET", "/api/v1/auth/demo-access"), ("POST", "/api/v1/auth/demo-access"), ("POST", "/api/v1/demo-requests")}
MATRIX = {
    ("POST", "/api/v1/admin/seed/reset"): {"ADMIN"}, ("GET", "/api/v1/demo-requests"): {"ADMIN"}, ("GET", "/api/v1/audit"): STAFF, ("GET", "/api/v1/audit/filters"): STAFF, ("GET", "/api/v1/auth/me"): ANY,
    ("GET", "/api/v1/borrowers"): ANY, ("GET", "/api/v1/borrowers/{borrower_id}"): ANY, ("GET", "/api/v1/borrowers/{borrower_id}/verification"): ANY,
    ("GET", "/api/v1/cases"): FIELD, ("POST", "/api/v1/cases"): MGR, ("GET", "/api/v1/cases/{case_id}"): FIELD, ("POST", "/api/v1/cases/{case_id}/activities"): FIELD,
    ("POST", "/api/v1/cases/{case_id}/assign"): MGR, ("POST", "/api/v1/cases/{case_id}/escalate"): FIELD, ("POST", "/api/v1/cases/{case_id}/follow-up"): FIELD, ("POST", "/api/v1/cases/{case_id}/status"): MGR,
    ("GET", "/api/v1/dashboard/summary"): STAFF, ("GET", "/api/v1/exceptions"): STAFF, ("GET", "/api/v1/exceptions/assignees"): STAFF, ("GET", "/api/v1/exceptions/{exception_id}"): STAFF,
    ("POST", "/api/v1/exceptions/{exception_id}/assign"): STAFF, ("POST", "/api/v1/exceptions/{exception_id}/resolve"): STAFF,
    ("POST", "/api/v1/imports"): STAFF, ("GET", "/api/v1/imports"): STAFF, ("GET", "/api/v1/imports/{job_id}"): STAFF, ("GET", "/api/v1/loans/{loan_id}"): ANY,
    ("GET", "/api/v1/recommendations"): FIELD, ("POST", "/api/v1/recommendations/run"): FIELD, ("POST", "/api/v1/recommendations/{rec_id}/approve"): MGR,
    ("POST", "/api/v1/recommendations/{rec_id}/override"): MGR, ("POST", "/api/v1/recommendations/{rec_id}/reject"): MGR,
    ("GET", "/api/v1/reconciliation"): STAFF, ("POST", "/api/v1/reconciliation/run"): STAFF, ("GET", "/api/v1/reconciliation/{record_id}"): STAFF,
    ("GET", "/api/v1/transactions"): ANY, ("POST", "/api/v1/verification/run"): {"MANAGER", "AGENT"}, ("GET", "/api/v1/verification/{verification_id}"): ANY,
}


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)


def all_routes():
    return {(m.upper(), p) for p, ms in app.openapi()["paths"].items() for m in ms}


def call(c, method, path):
    url = BASE.replace("/api/v1", "") + path.replace("{", "").replace("}", "")
    url = url.replace("borrower_id", "nope").replace("case_id", "nope").replace("exception_id", "nope").replace("job_id", "nope").replace("loan_id", "nope").replace("rec_id", "nope").replace("record_id", "nope").replace("verification_id", "nope")
    return c.request(method, url, json={} if method == "POST" and "imports" not in path else None, files={"file": ("a.csv", b"x")} if "imports" in path and method == "POST" else None)


def test_every_route_is_in_the_role_matrix():
    assert all_routes() == set(MATRIX) | PUBLIC


def test_every_api_route_requires_login(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as anon:
            for method, path in sorted(set(MATRIX)):
                r = await call(anon, method, path)
                assert r.status_code == 401, (method, path, r.status_code)
                assert r.json()["error"]["code"] == "NOT_AUTHENTICATED"
            assert (await anon.get(f"{BASE}/auth/session")).json() == {"user": None}
    run_db(body)


@pytest.mark.parametrize("role", ["admin", "manager", "agent"])
def test_role_matrix(run_db, monkeypatch, role):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            assert (await login(c, role)).status_code == 200
            name = {"admin": "ADMIN", "manager": "MANAGER", "agent": "AGENT"}[role]
            for (method, path), allowed in sorted(MATRIX.items()):
                if path == "/api/v1/admin/seed/reset" and name in allowed:
                    continue  # destructive: covered by test_admin_reset.py
                r = await call(c, method, path)
                if name in allowed:
                    assert r.status_code not in (401, 403) and r.status_code < 500, (name, method, path, r.status_code, r.text[:120])
                else:
                    assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN", (name, method, path, r.status_code)
    run_db(body)


def test_login_cookie_is_httponly_and_no_token_in_body(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            r = await login(c, "manager")
            cookie = r.headers["set-cookie"].lower()
            assert "httponly" in cookie and "samesite=" in cookie and "path=/" in cookie and "max-age=28800" in cookie
            text = r.text.lower()
            assert "token" not in text and "jwt" not in text and "eyj" not in r.text and "password" not in text and "hash" not in text
            out = await c.post(f"{BASE}/auth/logout")
            assert "max-age=0" in out.headers["set-cookie"].lower() or "expires=" in out.headers["set-cookie"].lower()
    run_db(body)


NEST = "[" * 3000 + "]" * 3000
BAD = [
    ("POST", "/auth/login", {"json": {"email": 123, "password": {"a": 1}}}), ("POST", "/auth/login", {"json": {}}), ("POST", "/auth/login", {"json": {"email": "a" * 100000, "password": "x"}}),
    ("POST", "/auth/login", {"content": b"{not json", "headers": {"content-type": "application/json"}}), ("POST", "/auth/login", {"content": b"\xff\xfe", "headers": {"content-type": "application/json"}}),
    ("GET", "/borrowers", {"params": {"limit": -1}}), ("GET", "/borrowers", {"params": {"limit": "abc"}}), ("GET", "/borrowers", {"params": {"skip": -5}}), ("GET", "/borrowers", {"params": {"q": "x" * 20000}}),
    ("GET", "/borrowers", {"params": {"dpd_bucket": "bad"}}), ("GET", "/borrowers", {"params": {"status": "bad"}}), ("GET", "/borrowers", {"params": {"q[$ne]": "x"}}),
    ("POST", "/verification/run", {"json": {"borrower_id": 123}}), ("POST", "/verification/run", {"json": {"txn_ids": "x"}}), ("POST", "/verification/run", {"json": {"borrower_id": {"$ne": None}}}),
    ("POST", "/verification/run", {"json": {"txn_ids": ["a"] * 5000}}), ("POST", "/verification/run", {"json": {"extra": 1}}),
    ("POST", "/cases/x/activities", {"json": {"type": "BAD"}}), ("POST", "/cases/x/activities", {"json": {"type": "NOTE", "note": "n" * 20000}}),
    ("POST", "/cases/x/activities", {"json": {"type": "PROMISE_TO_PAY", "promised_amount": "1e9999", "promised_date": "2026-12-20"}}), ("POST", "/cases/x/activities", {"json": {"type": "PROMISE_TO_PAY", "promised_amount": "NaN", "promised_date": "2026-12-20"}}),
    ("POST", "/cases/x/activities", {"json": {"type": "PROMISE_TO_PAY", "promised_amount": "5000", "promised_date": "2026-13-45"}}), ("POST", "/cases/x/follow-up", {"json": {"next_follow_up_at": "yesterday"}}),
    ("POST", "/cases/x/status", {"json": {"status": "ESCALATED"}}), ("POST", "/cases", {"json": {"loan_id": ["x"], "priority": "URGENT"}}),
    ("POST", "/recommendations/x/approve", {"json": {"note": "n", "extra": 1}}), ("POST", "/recommendations/x/override", {"json": {"action": "PROCEED", "reason": "long enough reason"}}),
    ("POST", "/exceptions/x/resolve", {"json": {"resolution_note": "ok note", "evidence_refs": [""]}}), ("POST", "/exceptions/x/assign", {"json": {"assignee_id": None}}),
    ("GET", "/audit", {"params": {"date_from": "not-a-date"}}), ("GET", "/audit", {"params": {"limit": 0}}), ("GET", "/audit", {"params": {"actor_id": "a" * 500}}),
    ("GET", "/borrowers/" + "z" * 5000, {}), ("GET", "/loans/%00%0a", {}), ("GET", "/cases/..%2f..%2fetc", {}),
    ("POST", "/imports", {"files": {"file": ("a.exe", b"MZ")}, "data": {"source_code": "SRC-UPI-A"}, "headers": {"Idempotency-Key": "k" * 20}}),
    ("POST", "/imports", {"files": {"file": ("a.json", NEST.encode())}, "data": {"source_code": "SRC-UPI-A"}, "headers": {"Idempotency-Key": "key-nest-000001"}}),
    ("POST", "/imports", {"files": {"file": ("a.csv", b"\x00\x01\x02")}, "data": {"source_code": "SRC-UPI-A"}, "headers": {"Idempotency-Key": "key-bin-0000001"}}),
    ("POST", "/imports", {"files": {"file": ("a.csv", b"")}, "data": {"source_code": "SRC-UPI-A"}, "headers": {"Idempotency-Key": "key-empty-000001"}}),
    ("POST", "/imports", {"data": {"source_code": "SRC-UPI-A"}}),
]


@pytest.mark.parametrize("role", ["manager", "agent"])
def test_invalid_input_never_returns_500(run_db, monkeypatch, role):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            await login(c, role)
            for method, path, kw in BAD:
                if role == "agent" and path.startswith("/imports"):
                    continue
                r = await c.request(method, f"{BASE}{path}", **kw)
                assert r.status_code < 500, (method, path[:40], r.status_code, r.text[:150])
                if r.status_code in (400, 422, 403, 404, 409, 413):
                    assert "error" in r.json() and "Traceback" not in r.text and "File \"" not in r.text
            for must in (("POST", "/verification/run", {"json": {"borrower_id": 123}}), ("GET", "/borrowers", {"params": {"limit": -1}}), ("POST", "/auth/login", {"json": {}})):
                assert (await c.request(must[0], f"{BASE}{must[1]}", **must[2])).status_code == 422
    run_db(body)
