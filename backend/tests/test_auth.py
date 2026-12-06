import logging
from datetime import datetime, timedelta, timezone

import httpx
import jwt
import pytest

from app.core import config, database
from app.core.security import COOKIE_NAME
from app.main import app
from database.seed import data as d
from database.seed.run import reset_demo_data
from tests.conftest import PASSWORDS

ORG_A, ORG_B = d.org_id("A"), d.org_id("B")
CREDS = {"manager": ("manager@demo.fieldcollect", "test-manager-pw"), "agent": ("agent@demo.fieldcollect", "test-agent-pw"),
         "admin": ("admin@demo.fieldcollect", "test-admin-pw"), "manager_b": ("manager.b@demo.fieldcollect", "test-manager-pw")}
BASE = "/api/v1"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)
    yield
    app.dependency_overrides.clear()


def client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def prepare(db, monkeypatch):
    monkeypatch.setattr(database, "db", db)
    await reset_demo_data(db, PASSWORDS)


async def login(c, who, password=None):
    email, pw = CREDS[who]
    return await c.post(f"{BASE}/auth/login", json={"email": email, "password": password or pw})


def test_wrong_password_rejected_and_unknown_email_indistinguishable(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            bad = await login(c, "manager", "wrong-password")
            ghost = await c.post(f"{BASE}/auth/login", json={"email": "nobody@demo.fieldcollect", "password": "x"})
            assert bad.status_code == ghost.status_code == 401
            assert bad.json() == ghost.json() == {"error": {"code": "INVALID_CREDENTIALS", "message": "Email or password is incorrect."}}
            assert COOKIE_NAME not in bad.cookies and (await c.get(f"{BASE}/auth/me")).status_code == 401
            ok = await login(c, "manager")
            assert ok.status_code == 200 and ok.json()["user"]["role"] == "MANAGER" and COOKIE_NAME in c.cookies

    run_db(body)


def test_no_cookie_gives_401_everywhere(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            for method, path in (("GET", "/auth/me"), ("GET", "/borrowers"), ("GET", f"/borrowers/{d.sid('borrower', 'A', 'BRW-001')}"), ("POST", "/admin/seed/reset")):
                r = await c.request(method, BASE + path)
                assert r.status_code == 401 and r.json()["error"]["code"] == "NOT_AUTHENTICATED", path

    run_db(body)


def test_invalid_tokens_rejected(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        uid = d.sid("user", "A", "manager")
        now = datetime.now(timezone.utc)
        claims = {"sub": uid, "org": ORG_A, "role": "ADMIN", "iat": now, "exp": now + timedelta(hours=1)}
        tokens = {
            "wrong secret (role escalation)": jwt.encode(claims, "attacker-secret", algorithm="HS256"),
            "expired": jwt.encode({**claims, "exp": now - timedelta(minutes=1)}, config.JWT_SECRET, algorithm="HS256"),
            "alg none": jwt.encode(claims, None, algorithm="none"),
            "garbage": "not.a.jwt",
        }
        async with client() as c:
            for label, token in tokens.items():
                r = await c.get(f"{BASE}/auth/me", cookies={COOKIE_NAME: token})
                assert r.status_code == 401, label
            good = jwt.encode(claims, config.JWT_SECRET, algorithm="HS256")
            r = await c.get(f"{BASE}/auth/me", cookies={COOKIE_NAME: good})
            assert r.status_code == 200 and r.json()["user"]["role"] == "MANAGER"  # role comes from the database, not the token claim
            await db.users.update_one({"id": uid}, {"$set": {"active": False}})
            assert (await c.get(f"{BASE}/auth/me", cookies={COOKIE_NAME: good})).status_code == 401

    run_db(body)


def test_agent_forbidden_on_admin_route_admin_allowed(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as agent, client() as manager, client() as admin:
            await login(agent, "agent"); await login(manager, "manager"); await login(admin, "admin")
            for who in (agent, manager):
                r = await who.post(f"{BASE}/admin/seed/reset")
                assert r.status_code == 403 and r.json()["error"]["code"] == "FORBIDDEN"
            r = await admin.post(f"{BASE}/admin/seed/reset")
            assert r.status_code == 200 and r.json()["counts"]["borrowers"] == 7
            assert (await admin.get(f"{BASE}/auth/me")).status_code == 200

    run_db(body)


def test_agent_sees_only_assigned_borrowers(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as agent, client() as manager:
            await login(agent, "agent"); await login(manager, "manager")
            refs = sorted(b["borrower_ref"] for b in (await agent.get(f"{BASE}/borrowers")).json()["items"])
            assert refs == ["BRW-001", "BRW-002", "BRW-003"]
            assert len((await manager.get(f"{BASE}/borrowers")).json()["items"]) == 6
            assigned = await agent.get(f"{BASE}/borrowers/{d.sid('borrower', 'A', 'BRW-001')}")
            assert assigned.status_code == 200 and assigned.json()["profile"]["borrower_ref"] == "BRW-001"
            for ref in ("BRW-004", "BRW-005", "BRW-006"):
                r = await agent.get(f"{BASE}/borrowers/{d.sid('borrower', 'A', ref)}")
                assert r.status_code == 404 and r.json()["error"]["code"] == "NOT_FOUND", ref
            assert (await manager.get(f"{BASE}/borrowers/{d.sid('borrower', 'A', 'BRW-004')}")).status_code == 200

    run_db(body)


def test_org_a_token_never_reaches_org_b(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        b01 = d.sid("borrower", "B", "BRW-B01")
        async with client() as a, client() as b:
            await login(a, "manager"); await login(b, "manager_b")
            assert (await a.get(f"{BASE}/borrowers/{b01}")).status_code == 404
            a_items = (await a.get(f"{BASE}/borrowers")).json()["items"]
            assert a_items and not [i for i in a_items if i["borrower_ref"] == "BRW-B01"]
            sneaky = (await a.get(f"{BASE}/borrowers", params={"organization_id": ORG_B, "assigned_agent_id": "x"})).json()["items"]
            assert sorted(i["borrower_ref"] for i in sneaky) == sorted(i["borrower_ref"] for i in a_items) and len(sneaky) == 6
            assert (await a.get(f"{BASE}/borrowers/{b01}", params={"organization_id": ORG_B})).status_code == 404
            b_items = (await b.get(f"{BASE}/borrowers")).json()["items"]
            assert [i["borrower_ref"] for i in b_items] == ["BRW-B01"]
            for ref in ("BRW-001", "BRW-004"):
                assert (await b.get(f"{BASE}/borrowers/{d.sid('borrower', 'A', ref)}")).status_code == 404
            r = await a.post(f"{BASE}/auth/login", json={"email": CREDS["manager"][0], "password": CREDS["manager"][1], "organization_id": ORG_B})
            assert r.json()["user"]["organization_id"] == ORG_A

    run_db(body)


def test_passwords_and_hashes_never_in_responses_or_logs(run_db, monkeypatch, caplog):
    async def body(db):
        await prepare(db, monkeypatch)
        caplog.set_level(logging.DEBUG)
        hashes = [u["password_hash"] async for u in db.users.find({})]
        secrets = [pw for _, pw in CREDS.values()] + ["wrong-password-xyz"] + hashes
        texts = []
        async with client() as c:
            texts.append((await login(c, "agent", "wrong-password-xyz")).text)
            for who in ("agent", "manager", "admin", "manager_b"):
                texts.append((await login(c, who)).text)
            texts += [(await c.get(f"{BASE}/auth/me")).text, (await c.get(f"{BASE}/borrowers")).text, (await c.post(f"{BASE}/auth/logout")).text]
        app_logs = "\n".join(r.getMessage() for r in caplog.records if not r.name.startswith("pymongo"))  # the driver's own DEBUG command log is off in the app (INFO level)
        assert app_logs, "expected application log lines"
        blob = "\n".join(texts) + app_logs
        for secret in secrets:
            assert secret not in blob
        assert "password_hash" not in blob and '"password"' not in blob

    run_db(body)


def test_cookie_flags(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        monkeypatch.setattr(config, "COOKIE_SECURE", True)
        async with client() as c:
            header = (await login(c, "admin")).headers["set-cookie"]
            for flag in (f"{COOKIE_NAME}=", "HttpOnly", "Secure", "SameSite=lax", "Path=/", "Max-Age=28800"):
                assert flag in header, (flag, header)
            out = (await c.post(f"{BASE}/auth/logout")).headers["set-cookie"]
            assert "Max-Age=0" in out and "HttpOnly" in out

    run_db(body)


def test_lockout_after_five_failures_then_correct_password_still_blocked(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            for _ in range(4):
                assert (await login(c, "agent", "bad")).status_code == 401
            assert (await login(c, "agent")).status_code == 200  # a success resets the counter
            for _ in range(5):
                assert (await login(c, "agent", "bad")).status_code == 401
            locked = await login(c, "agent")
            assert locked.status_code == 429 and locked.json()["error"]["code"] == "ACCOUNT_LOCKED"
            assert (await login(c, "manager")).status_code == 200  # other accounts unaffected
            await db.login_attempts.update_one({"email": CREDS["agent"][0]}, {"$set": {"locked_until": datetime.now(timezone.utc) - timedelta(seconds=1)}})
            assert (await login(c, "agent")).status_code == 200
            for _ in range(5):
                await c.post(f"{BASE}/auth/login", json={"email": "ghost@demo.fieldcollect", "password": "x"})
            r = await c.post(f"{BASE}/auth/login", json={"email": "ghost@demo.fieldcollect", "password": "x"})
            assert r.status_code == 429  # unknown emails are throttled the same way

    run_db(body)


def test_login_logout_audited_with_right_organisation(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            await login(c, "manager_b", "bad")
            await login(c, "manager_b")
            await c.post(f"{BASE}/auth/logout")
            assert (await c.get(f"{BASE}/auth/me")).status_code == 401
        rows = await db.audit_logs.find({"organization_id": ORG_B}, {"_id": 0}).sort("at", 1).to_list(None)
        assert [r["event_type"] for r in rows] == ["LOGIN_FAILED", "LOGIN_SUCCESS", "LOGOUT"]
        assert all(r["stage"] == "ACCESS" and r["actor"]["role"] == "MANAGER" and r["entity_type"] == "user" for r in rows)
        assert await db.audit_logs.count_documents({"organization_id": ORG_A}) == 0
        assert "password" not in str(rows).lower().replace("bad_password", "")

    run_db(body)


def test_cross_site_writes_blocked_but_same_origin_and_non_browser_allowed(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as c:
            email, pw = CREDS["manager"]
            payload = {"email": email, "password": pw}
            for site in ("cross-site", "same-site", "none"):
                r = await c.post(f"{BASE}/auth/login", json=payload, headers={"Sec-Fetch-Site": site})
                assert r.status_code == 403 and r.json()["error"]["code"] == "CSRF_BLOCKED", site
            assert (await c.post(f"{BASE}/auth/login", json=payload, headers={"Sec-Fetch-Site": "same-origin"})).status_code == 200
            assert (await c.get(f"{BASE}/auth/me", headers={"Sec-Fetch-Site": "cross-site"})).status_code == 200  # reads are not writes; CORS covers them
            assert (await c.post(f"{BASE}/auth/logout", headers={"Sec-Fetch-Site": "cross-site"})).status_code == 403

    run_db(body)
