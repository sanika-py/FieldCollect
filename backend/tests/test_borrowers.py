from datetime import datetime, timezone

import httpx
import pytest

from app.core import config, database
from app.main import app
from database.seed import data as d
from database.seed.run import reset_demo_data
from tests.conftest import PASSWORDS
from tests.test_auth import BASE, CREDS, client, login, prepare

REFS = ["BRW-001", "BRW-002", "BRW-003", "BRW-004", "BRW-005", "BRW-006"]


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)
    yield


async def refs(c, **params):
    r = await c.get(f"{BASE}/borrowers", params=params)
    assert r.status_code == 200, r.text
    body = r.json()
    return [i["borrower_ref"] for i in body["items"]], body


def test_search_filters_and_masking(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            assert (await refs(m, q="Asha"))[0] == ["BRW-001"]
            assert (await refs(m, q="asha"))[0] == ["BRW-001"]
            assert (await refs(m, q="LN-1003"))[0] == ["BRW-003"]
            assert (await refs(m, q="brw-00"))[0] == REFS
            assert (await refs(m, q="Zzz-nobody"))[0] == []
            assert (await refs(m, q=".*"))[0] == []  # not treated as a pattern
            assert (await refs(m, dpd_bucket="31-60"))[0] == ["BRW-003"]
            assert (await refs(m, dpd_bucket="1-30"))[0] == ["BRW-001", "BRW-002", "BRW-004"]
            assert (await refs(m, dpd_bucket="Current"))[0] == ["BRW-005", "BRW-006"]
            assert (await refs(m, dpd_bucket="90+"))[0] == []
            assert (await refs(m, status="ACTIVE"))[0] == REFS and (await refs(m, status="CLOSED"))[0] == []
            agent_id = d.sid("user", "A", "agent")
            assert (await refs(m, agent=agent_id))[0] == ["BRW-001", "BRW-002", "BRW-003"]
            assert (await refs(m, agent="unassigned"))[0] == ["BRW-004", "BRW-005", "BRW-006"]
            assert (await refs(m, q="a", dpd_bucket="1-30", agent=agent_id))[0] == ["BRW-001", "BRW-002"]
            assert (await m.get(f"{BASE}/borrowers", params={"dpd_bucket": "bogus"})).status_code == 422
            items, payload = await refs(m)
            first = payload["items"][0]
            assert first["phone_masked"] == "XXXXXX4101" and first["source"] == "simulated" and first["agent"]["full_name"] == "Demo Agent A"
            assert first["outstanding_paise"] == 1700000 and first["dpd"] == 12 and first["last_payment"]["amount_paise"] == 850000
            assert payload["agents"] == [{"id": agent_id, "full_name": "Demo Agent A"}] and payload["total"] == 6
            by_ref = {i["borrower_ref"]: i for i in payload["items"]}
            assert by_ref["BRW-004"]["last_payment"] is None  # only a PENDING debit
            assert "password" not in str(payload).lower() and not any(len(i["phone_masked"]) < 10 or not i["phone_masked"].startswith("XXXXXX") for i in payload["items"])

    run_db(body)


def test_agent_scope_cannot_be_widened_by_filters(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as a:
            await login(a, "agent")
            assert (await refs(a))[0] == REFS[:3]
            assert (await refs(a, agent="unassigned"))[0] == []
            assert (await refs(a, agent=d.sid("user", "A", "admin")))[0] == []
            assert (await refs(a, dpd_bucket="Current"))[0] == []
            assert (await refs(a, q="Neha"))[0] == []
            assert (await refs(a, dpd_bucket="31-60"))[0] == ["BRW-003"]
            assert (await refs(a))[1]["agents"] == []

    run_db(body)


def test_pagination(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            pages = [await refs(m, limit=2, skip=s) for s in (0, 2, 4, 6)]
            assert [p[0] for p in pages] == [REFS[:2], REFS[2:4], REFS[4:], []]
            assert all(p[1]["total"] == 6 and p[1]["limit"] == 2 for p in pages)
            assert (await refs(m, limit=2, skip=1))[0] == REFS[1:3]
            assert (await refs(m, limit=2, skip=0, dpd_bucket="1-30"))[1]["total"] == 3
            for bad in ({"limit": 0}, {"limit": 101}, {"skip": -1}):
                assert (await m.get(f"{BASE}/borrowers", params=bad)).status_code == 422

    run_db(body)


def test_verification_filter_uses_latest_record_and_worst_status(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        org = d.org_id("A")
        txn = await db.payment_transactions.find_one({"organization_id": org, "txn_ref": "412345678901"})
        base = dict(organization_id=org, txn_id=txn["id"], checks=[], failed_checks=[], evidence_refs=[], explanation="t", rule_version="t",
                    created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc))
        await db.verification_records.insert_many([
            {**base, "id": "v1", "status": "FAILED", "verified_at": datetime(2026, 12, 3, tzinfo=timezone.utc)},
            {**base, "id": "v2", "status": "VERIFIED", "verified_at": datetime(2026, 12, 4, tzinfo=timezone.utc)},
        ])
        async with client() as m:
            await login(m, "manager")
            assert (await refs(m, verification="VERIFIED"))[0] == ["BRW-001"]  # the later record wins
            assert (await refs(m, verification="UNVERIFIED"))[0] == REFS[1:]
            assert (await refs(m, verification="FAILED"))[0] == []
            await db.verification_records.insert_one({**base, "id": "v3", "status": "MISMATCH", "verified_at": datetime(2026, 12, 5, tzinfo=timezone.utc)})
            assert (await refs(m, verification="MISMATCH"))[0] == ["BRW-001"]
            r = await m.get(f"{BASE}/borrowers/{d.sid('borrower', 'A', 'BRW-001')}")
            assert r.json()["latest_verification"]["status"] == "MISMATCH" and len(r.json()["verifications"]) == 3

    run_db(body)


def test_360_loads_for_all_six_borrowers_with_expected_figures(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            keys = {"profile", "loans", "payments", "verifications", "latest_verification", "reconciliation", "activities", "recommendation", "sync", "overall_verification"}
            data = {}
            for ref in REFS:
                r = await m.get(f"{BASE}/borrowers/{d.sid('borrower', 'A', ref)}")
                assert r.status_code == 200 and set(r.json()) == keys, ref
                p = r.json()
                assert p["profile"]["source"] == "simulated" and p["profile"]["pan_masked"].startswith("XXXXXX") and len(p["loans"]) == 1
                assert len(p["loans"][0]["schedule"]) == 12 and p["recommendation"] is None and p["latest_verification"] is None
                assert p["overall_verification"]["status"] == "UNVERIFIED" and p["overall_verification"]["never_run"] == p["overall_verification"]["total"] >= 1
                assert p["sync"]["sources"] and all(s["is_simulated"] for s in p["sync"]["sources"])
                data[ref] = p
            l1 = data["BRW-001"]["loans"][0]
            assert (l1["source_reported_balance_paise"], l1["lender_confirmed_balance_paise"], l1["provisional"], l1["overdue_paise"]) == (850000, 1700000, True, 850000)
            assert l1["balance_difference_paise"] == -850000
            pay1 = data["BRW-001"]["payments"][0]
            assert pay1["txn_ref"] == "412345678901" and pay1["amount_paise"] == 850000 and pay1["in_lender_ledger"] is False and pay1["ledger_amount_paise"] is None
            pay2 = data["BRW-002"]["payments"][0]
            assert pay2["amount_paise"] == 1200000 and pay2["ledger_amount_paise"] == 1150000
            l3 = data["BRW-003"]["loans"][0]
            assert l3["provisional"] is False and l3["dpd_bucket"] == "31-60" and l3["overdue_paise"] == 1240000
            assert len(data["BRW-005"]["payments"]) == 2 and {p["source_code"] for p in data["BRW-005"]["payments"]} == {"SRC-UPI-A", "SRC-UPI-B"}
            assert data["BRW-004"]["payments"][0]["source_status"] == "PENDING"
            assert data["BRW-006"]["sync"]["sources"][0]["code"] == "SRC-BANK-STALE"
            assert data["BRW-006"]["sync"]["as_of"].startswith("2026-12-05T10:00") and data["BRW-006"]["sync"]["freshness_hours"] == 24
            raw = str(data)
            assert "password" not in raw.lower() and "organization_id" not in raw

    run_db(body)


def test_loans_endpoint_scoping(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        loan = lambda ref: d.sid("loan", "A", ref)
        async with client() as a, client() as m, client() as b:
            await login(a, "agent"); await login(m, "manager"); await login(b, "manager_b")
            ok = await a.get(f"{BASE}/loans/{loan('LN-1001')}")
            assert ok.status_code == 200 and len(ok.json()["schedule"]) == 12 and ok.json()["provisional"] is True
            assert (await a.get(f"{BASE}/loans/{loan('LN-1004')}")).status_code == 404
            assert (await m.get(f"{BASE}/loans/{loan('LN-1004')}")).status_code == 200
            assert (await b.get(f"{BASE}/loans/{loan('LN-1001')}")).status_code == 404
            assert (await m.get(f"{BASE}/loans/{d.sid('loan', 'B', 'LN-B101')}")).status_code == 404
            assert (await client().get(f"{BASE}/loans/{loan('LN-1001')}")).status_code == 401

    run_db(body)
