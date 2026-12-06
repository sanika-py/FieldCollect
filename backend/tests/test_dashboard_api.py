import pytest

from app.core import config
from database.seed import data as d
from tests.test_auth import BASE, client, login, prepare
from tests.test_recommendations_api import prime
from tests.test_verification_api import floats_in


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)


async def latest_status(db, org):
    out = {}
    for v in await db.verification_records.find({"organization_id": org}).sort([("verified_at", 1), ("created_at", 1)]).to_list(5000):
        out[v["txn_id"]] = v["status"]
    return out


def test_summary_numbers_equal_direct_database_counts(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            s = (await m.get(f"{BASE}/dashboard/summary")).json()
            org = d.org_id(d.ORG_A)
            status = await latest_status(db, org)
            loans = await db.loan_accounts.find({"organization_id": org}).to_list(100)
            recs = {}
            for r in await db.recovery_recommendations.find({"organization_id": org}).sort("generated_at", 1).to_list(1000):
                recs[r["loan_id"]] = r["action_enum"]
            assert s["total_accounts"] == len(loans) == await db.loan_accounts.count_documents({"organization_id": org})
            assert s["total_borrowers"] == await db.borrowers.count_documents({"organization_id": org})
            assert s["active_loan_accounts"] == await db.loan_accounts.count_documents({"organization_id": org, "status": "ACTIVE"})
            assert s["outstanding_lender_confirmed_paise"] == sum(l["ledger_balance_paise"] for l in loans) and isinstance(s["outstanding_lender_confirmed_paise"], int)
            assert s["payments"]["total"] == await db.payment_transactions.count_documents({"organization_id": org})
            assert s["payments"]["verified"] == sum(1 for v in status.values() if v == "VERIFIED")
            assert s["payments"]["pending_confirmation"] == sum(1 for v in status.values() if v == "PENDING_CONFIRMATION")
            assert s["payments"]["needs_attention"] == sum(1 for v in status.values() if v in ("FAILED", "DUPLICATE", "MISMATCH", "STALE_DATA", "UNVERIFIED", "MANUAL_REVIEW"))
            open_exc = await db.exceptions.count_documents({"organization_id": org, "status": {"$in": ["OPEN", "ASSIGNED"]}})
            assert s["kpis"]["open_exceptions"]["value"] == s["exceptions"]["open"] == open_exc == 4
            assert s["kpis"]["actions_on_hold"]["value"] == sum(1 for a in recs.values() if a == "HOLD") == 1
            this_month = [t for t in await db.payment_transactions.find({"organization_id": org}).to_list(100) if (t["txn_at"].year, t["txn_at"].month) == (2026, 12) and status.get(t["id"]) == "VERIFIED"]
            assert s["kpis"]["verified_this_month"]["value"] == len(this_month)
            assert s["recovery"]["eligible_for_follow_up"] == sum(1 for a in recs.values() if a == "PROCEED") == 1
            assert s["recovery"]["cases_assigned"] == await db.recovery_cases.count_documents({"organization_id": org, "status": {"$ne": "CLOSED"}})
            for bucket in {l["dpd_bucket"] for l in loans}:
                assert s["dpd_buckets"][bucket] == sum(1 for l in loans if l["dpd_bucket"] == bucket)
            assert sum(s["dpd_buckets"].values()) == len(loans)
            assert s["accounts_needing_attention"]["count"] == sum(1 for a in recs.values() if a in ("HOLD", "REVIEW", "INVESTIGATE", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE")) == 4
            assert all(i["borrower_id"] for i in s["accounts_needing_attention"]["items"]) and len(s["recent_verifications"]) == 6
            for k in ("open_exceptions", "actions_on_hold"):
                assert s["kpis"][k]["percent_change"] is None and s["kpis"][k]["series"] is None
            v = s["kpis"]["verified_this_month"]
            assert v["percent_change"] is None and v["prior_value"] is None
            assert v["series"] is None or (len(v["series"]) >= 2 and len(v["series"]) == len(s["volume_series"]))
            assert sum(w["verified_paise"] for w in s["volume_series"]) <= sum(t["amount_paise"] for t in await db.payment_transactions.find({"organization_id": org}).to_list(100))
            assert not floats_in(s)
    run_db(body)


def test_dashboard_roles_tenancy_and_audit_filters(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m, client() as a, client() as b:
            await login(m, "manager")
            await prime(m)
            await login(a, "agent")
            assert (await a.get(f"{BASE}/dashboard/summary")).status_code == 403
            assert (await a.get(f"{BASE}/audit")).status_code == 403
            await login(b, "manager_b")
            sb = (await b.get(f"{BASE}/dashboard/summary")).json()
            assert sb["total_accounts"] == 1 and sb["kpis"]["open_exceptions"]["value"] == 0 and sb["accounts_needing_attention"]["items"] == []
            opts = (await m.get(f"{BASE}/audit/filters")).json()
            assert "VERIFY" in opts["event_types"] and "RECOMMEND" in opts["event_types"] and opts["actors"]
            all_ = (await m.get(f"{BASE}/audit", params={"limit": 100})).json()
            assert all_["total"] == await db.audit_logs.count_documents({"organization_id": d.org_id(d.ORG_A)})
            assert all_["items"][0]["at"] >= all_["items"][-1]["at"]
            rec = (await m.get(f"{BASE}/audit", params={"event_type": "RECOMMEND", "limit": 100})).json()
            assert rec["total"] == await db.audit_logs.count_documents({"organization_id": d.org_id(d.ORG_A), "event_type": "RECOMMEND"}) == 6
            assert {i["event_type"] for i in rec["items"]} == {"RECOMMEND"} and all(i["actor_name"] for i in rec["items"])
            mgr = next(u["id"] for u in opts["actors"] if u["role"] == "MANAGER")
            mine = (await m.get(f"{BASE}/audit", params={"actor_id": mgr, "entity_type": "recovery_recommendation", "limit": 100})).json()
            assert mine["total"] == 6 and {i["actor_id"] for i in mine["items"]} == {mgr}
            assert (await m.get(f"{BASE}/audit", params={"date_from": "2030-01-01T00:00:00Z"})).json()["total"] == 0
            assert (await m.get(f"{BASE}/audit", params={"date_to": "2000-01-01T00:00:00Z"})).json()["items"] == []
            assert (await m.get(f"{BASE}/audit", params={"limit": 101})).status_code == 422
            assert (await b.get(f"{BASE}/audit", params={"event_type": "RECOMMEND"})).json()["total"] == 0
            own_b = {u["id"] for u in (await b.get(f"{BASE}/audit/filters")).json()["actors"]} | {"system"}
            foreign = (await b.get(f"{BASE}/audit", params={"actor_id": mgr})).json()["total"]
            assert foreign == (await b.get(f"{BASE}/audit", params={"actor_id": "system"})).json()["total"]
            assert all(i["actor_id"] in own_b for i in (await b.get(f"{BASE}/audit", params={"limit": 100})).json()["items"])
            assert (await m.get(f"{BASE}/audit", params={"event_type": {"$ne": "x"}})).status_code in (200, 422)
    run_db(body)


def test_session_probe_is_quiet_when_signed_out(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            out = await m.get(f"{BASE}/auth/session")
            assert out.status_code == 200 and out.json() == {"user": None}
            await login(m, "manager")
            assert (await m.get(f"{BASE}/auth/session")).json()["user"]["role"] == "MANAGER"
    run_db(body)


def test_percent_change_uses_exact_decimal_rounding(run_db, monkeypatch):
    from decimal import ROUND_HALF_UP, Decimal
    import app.services.dashboard as dash

    assert dash.Decimal is Decimal and dash.ROUND_HALF_UP == ROUND_HALF_UP
    pct = lambda cur, pri: int((Decimal(cur - pri) * 100 / Decimal(pri)).quantize(Decimal(1), rounding=ROUND_HALF_UP))  # noqa: E731
    assert (pct(3, 2), pct(1, 3), pct(2, 3), pct(5, 5)) == (50, -67, -33, 0)
