import httpx
import pytest

from app.api import admin as admin_module
from app.core import config
from app.core.security import Actor, current_user
from app.main import app
from database.seed import data as d

ORG_A = d.org_id("A")


def _client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.fixture(autouse=True)
def _clean_overrides():
    yield
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def _passwords(monkeypatch):
    from tests.conftest import PASSWORDS

    for k, v in PASSWORDS.items():
        monkeypatch.setenv(k, v)


def test_reset_requires_authentication(run_db):
    async def body(db):
        async with _client() as c:
            r = await c.post("/api/v1/admin/seed/reset")
        assert r.status_code == 401 and r.json()["error"]["code"] == "NOT_AUTHENTICATED"

    run_db(body)


@pytest.mark.parametrize("role", ["AGENT", "MANAGER"])
def test_reset_forbidden_for_non_admin(run_db, role):
    async def body(db):
        app.dependency_overrides[current_user] = lambda: Actor("u", role, ORG_A)
        async with _client() as c:
            r = await c.post("/api/v1/admin/seed/reset")
        assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"

    run_db(body)


def test_reset_blocked_when_demo_mode_is_off(run_db, monkeypatch):
    async def body(db):
        monkeypatch.setattr(admin_module.database, "db", db)
        monkeypatch.setattr(config, "DEMO_MODE", False)
        app.dependency_overrides[current_user] = lambda: Actor("u", "ADMIN", ORG_A)
        async with _client() as c:
            r = await c.post("/api/v1/admin/seed/reset")
        assert r.status_code == 403 and r.json()["error"]["code"] == "DEMO_MODE_OFF"
        assert await db.borrowers.count_documents({}) == 0

    run_db(body)


def test_admin_reset_restores_the_demo_set_and_audits_it(run_db, monkeypatch):
    async def body(db):
        monkeypatch.setattr(admin_module.database, "db", db)
        monkeypatch.setattr(config, "DEMO_MODE", True)
        app.dependency_overrides[current_user] = lambda: Actor("admin-1", "ADMIN", ORG_A)
        async with _client() as c:
            first = await c.post("/api/v1/admin/seed/reset")
            await db.borrowers.update_one({"borrower_ref": "BRW-001", "organization_id": ORG_A}, {"$set": {"full_name": "Tampered"}})
            await db.borrowers.insert_one({"id": "stray", "organization_id": ORG_A, "borrower_ref": "BRW-999"})
            second = await c.post("/api/v1/admin/seed/reset")
        assert first.status_code == second.status_code == 200
        assert second.json()["counts"]["borrowers"] == 7 and second.json()["status"] == "reset"
        assert await db.borrowers.count_documents({"organization_id": ORG_A}) == 6
        assert (await db.borrowers.find_one({"borrower_ref": "BRW-001"}))["full_name"] == "Asha Verma"
        events = await db.audit_logs.find({"event_type": "SEED_RESET", "organization_id": ORG_A}, {"_id": 0}).to_list(None)
        assert len(events) == 2 and events[0]["actor"] == {"user_id": "admin-1", "role": "ADMIN"} and events[0]["stage"] == "ADMIN"
        assert await db.audit_logs.count_documents({"event_type": "SEED_RESET", "organization_id": d.org_id("B")}) == 2
        other = await db.audit_logs.find({"event_type": "SEED_RESET", "organization_id": d.org_id("B")}, {"_id": 0}).to_list(None)
        assert all(e["actor"] == {"user_id": "system", "role": "SYSTEM"} for e in other)

    run_db(body)


def test_health_still_reports_ok():
    import asyncio

    async def go():
        async with _client() as c:
            return (await c.get("/api/health")).json()

    body = asyncio.run(go())
    assert body["status"] == "ok" and body["db"] == "connected"
