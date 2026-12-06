"""Build Book Part 1 section 15.2 tests A to J, run against the isolated test database."""
import csv
import io
import uuid

import pytest

from app.core import config
from app.core.clock import now as clock_now
from app.core.security import hash_password
from database.seed import data as d
from tests.test_auth import BASE, client, login, prepare
from tests.test_recommendations_api import prime, recs
from tests.test_verification_api import bid, floats_in, upload

ORG_A, ORG_B = d.org_id(d.ORG_A), d.org_id(d.ORG_B)


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)


async def add_agent(db, org_key: str, email: str, password: str) -> str:
    """Inserts an extra AGENT user into the throwaway test database only (the demo seed has one agent, in Org A)."""
    role = await db.roles.find_one({"name": "AGENT"}) or await db.roles.find_one({"code": "AGENT"})
    uid = str(uuid.uuid4())
    ts = clock_now()
    await db.users.insert_one({"id": uid, "created_at": ts, "updated_at": ts, "organization_id": d.org_id(org_key), "email": email, "full_name": f"Test Agent {org_key}2",
                               "role_id": role["id"], "role": "AGENT", "active": True, "password_hash": hash_password(password)})
    return uid


async def txn_status(db, ref):
    txns = await db.payment_transactions.find({"organization_id": ORG_A, "borrower_ref_reported": ref}).to_list(20)
    out = []
    for t in txns:
        v = await db.verification_records.find({"txn_id": t["id"]}).sort("verified_at", -1).to_list(1)
        out.append((t, v[0] if v else None))
    return out


def test_A_verified(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            (t, v), = await txn_status(db, "BRW-001")
            assert v["status"] == "VERIFIED" and t["amount_paise"] == 850000
            rec = await db.reconciliation_records.find_one({"txn_id": t["id"]})
            assert rec is not None and rec["ledger_entry_found"] is False  # the ledger was checked and has no entry for it
            assert v["checks"] and all("name" in c and "passed" in c for c in v["checks"])
    run_db(body)


def test_B_pending(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        loans_before = await db.loan_accounts.find({"organization_id": ORG_A}).sort("loan_ref", 1).to_list(20)
        emi_before = await db.emi_schedule.find({"organization_id": ORG_A}).sort([("loan_id", 1), ("instalment_no", 1)]).to_list(200)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            (t, v), = await txn_status(db, "BRW-004")
            assert v["status"] == "PENDING_CONFIRMATION"
            by, _ = await recs(m)
            assert by["BRW-004"]["action"] == "WAIT" and by["BRW-004"]["reason_codes"] == ["PAYMENT_PENDING_CONFIRMATION"]
            assert await db.loan_accounts.find({"organization_id": ORG_A}).sort("loan_ref", 1).to_list(20) == loans_before  # nothing counted as paid
            assert await db.emi_schedule.find({"organization_id": ORG_A}).sort([("loan_id", 1), ("instalment_no", 1)]).to_list(200) == emi_before
            s = (await m.get(f"{BASE}/dashboard/summary")).json()
            assert s["payments"]["pending_confirmation"] == 1
    run_db(body)


def test_C_mismatch(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            (t, _), = await txn_status(db, "BRW-002")
            rec = await db.reconciliation_records.find_one({"txn_id": t["id"]})
            assert rec["status"] == "MISMATCH" and rec["diff_paise"] == 50000
            excs = await db.exceptions.find({"organization_id": ORG_A, "txn_id": t["id"]}).to_list(10)
            assert len(excs) == 1 and excs[0]["exception_type"] == "AMOUNT_DIFFERENCE" and excs[0]["status"] == "OPEN"
            by, _ = await recs(m)
            assert by["BRW-002"]["action"] == "REVIEW"
            await m.post(f"{BASE}/reconciliation/run", json={})  # a second run must not open a second exception
            assert await db.exceptions.count_documents({"organization_id": ORG_A, "txn_id": t["id"]}) == 1
    run_db(body)


def test_D_duplicate(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            rows = await txn_status(db, "BRW-005")
            assert len(rows) == 2 and [v["status"] for _, v in rows] == ["DUPLICATE", "DUPLICATE"]
            t0 = rows[0][0]
            source = await db.transaction_sources.find_one({"id": t0["source_id"]})
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(["txn_ref", "loan_ref", "borrower_ref", "amount", "mode", "status", "txn_at"])
            w.writerow([t0["txn_ref"], t0["loan_ref_reported"], t0["borrower_ref_reported"], f"{t0['amount_paise'] // 100}.{t0['amount_paise'] % 100:02d}", t0["mode"], t0["source_status"], t0["txn_at"].isoformat()])
            total = await db.payment_transactions.count_documents({})
            r = await upload(m, name="dup.csv", content=buf.getvalue().encode(), key="key-spec-dup-0001", source=source["code"])
            job = (await m.get(f"{BASE}/imports/{r.json()['job_id']}")).json()
            assert (job["records_inserted"], job["records_duplicate"]) == (0, 1) and await db.payment_transactions.count_documents({}) == total
            by, _ = await recs(m)
            assert by["BRW-005"]["action"] == "INVESTIGATE" and "PAYMENT_DUPLICATE" in by["BRW-005"]["reason_codes"]
    run_db(body)


def test_E_stale(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            (t, v), = await txn_status(db, "BRW-006")
            assert v["status"] == "STALE_DATA"
            by, _ = await recs(m)
            assert by["BRW-006"]["action"] == "REFRESH_DATA"
    run_db(body)


def test_F_overdue(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            (t, v), = await txn_status(db, "BRW-003")
            assert v["status"] == "VERIFIED"
            by, _ = await recs(m)
            assert by["BRW-003"]["action"] == "PROCEED" and by["BRW-003"]["dpd"] == 45
            assert (await db.loan_accounts.find_one({"id": by["BRW-003"]["loan_id"]}))["dpd"] == 45
    run_db(body)


def test_G_tenant_isolation(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as a, client() as b:
            await login(a, "manager")
            await login(b, "manager_b")
            await prime(a)
            bb = bid("BRW-B01", "B")
            assert (await b.post(f"{BASE}/verification/run", json={"borrower_id": bb})).status_code == 200
            await b.post(f"{BASE}/reconciliation/run", json={})
            await b.post(f"{BASE}/recommendations/run", json={})
            brec = (await b.get(f"{BASE}/recommendations")).json()["items"][0]
            b_agent = await add_agent(db, d.ORG_B, "agent.b@test.fieldcollect", "test-agent-b-pw")  # Org B has no seeded agent; without one no Org B case exists to probe
            case = await b.post(f"{BASE}/cases", json={"loan_id": brec["loan_id"], "agent_id": b_agent})
            assert case.status_code == 201, case.text
            ids = {"borrowers": bb, "loans": brec["loan_id"]}
            for path in (f"/borrowers/{bb}", f"/borrowers/{bb}/verification", f"/loans/{brec['loan_id']}"):
                assert (await a.get(f"{BASE}{path}")).status_code == 404, path
            assert (await a.post(f"{BASE}/verification/run", json={"borrower_id": bb})).status_code == 404
            assert (await a.post(f"{BASE}/reconciliation/run", json={"borrower_id": bb})).status_code == 404
            assert (await a.post(f"{BASE}/recommendations/run", json={"borrower_id": bb})).status_code == 404
            assert (await a.post(f"{BASE}/recommendations/{brec['id']}/approve", json={})).status_code == 404
            assert (await a.post(f"{BASE}/recommendations/{brec['id']}/reject", json={"reason": "not mine to reject"})).status_code == 404
            assert (await a.post(f"{BASE}/cases", json={"loan_id": brec["loan_id"]})).status_code == 404
            cid = case.json()["id"]
            assert (await a.get(f"{BASE}/cases/{cid}")).status_code == 404 and (await a.post(f"{BASE}/cases/{cid}/activities", json={"type": "NOTE", "note": "x"})).status_code == 404
            for path in (f"/cases/{cid}/assign", f"/cases/{cid}/escalate", f"/cases/{cid}/follow-up", f"/cases/{cid}/status"):
                assert (await a.post(f"{BASE}{path}", json={})).status_code in (404, 422), path  # 422 only when the body is checked before the lookup
            assert (await a.post(f"{BASE}/cases/{cid}/escalate", json={"reason": "probing another lender"})).status_code == 404
            for coll, path in (("payment_transactions", "/transactions/{}"), ("exceptions", "/exceptions/{}"), ("reconciliation_records", "/reconciliation/{}"), ("verification_records", "/verification/{}"), ("import_jobs", "/imports/{}")):
                for doc in await db[coll].find({"organization_id": ORG_B}).to_list(20):
                    assert (await a.get(f"{BASE}{path.format(doc['id'])}")).status_code == 404, (coll, doc["id"])
            b_refs = {"BRW-B01"}
            lists = [(await a.get(f"{BASE}/borrowers", params={"limit": 100})).json()["items"], (await a.get(f"{BASE}/recommendations")).json()["items"], (await a.get(f"{BASE}/cases")).json()["items"],
                     (await a.get(f"{BASE}/exceptions", params={"limit": 100})).json()["items"], (await a.get(f"{BASE}/reconciliation", params={"limit": 100})).json()["items"], (await a.get(f"{BASE}/imports")).json().get("items", []),
                     (await a.get(f"{BASE}/transactions", params={"limit": 100})).json().get("items", [])]
            blob = str(lists) + str((await a.get(f"{BASE}/audit", params={"limit": 100})).json()) + str((await a.get(f"{BASE}/dashboard/summary")).json())
            assert "BRW-B01" not in blob and bb not in blob and brec["loan_id"] not in blob
            assert (await a.get(f"{BASE}/dashboard/summary")).json()["total_accounts"] == 6
    run_db(body)


def test_H_idempotent_import(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            first = await upload(m, key="key-spec-h-0001")
            assert first.status_code == 202
            count = await db.payment_transactions.count_documents({})
            replay = await upload(m, key="key-spec-h-0001")
            assert replay.json()["replayed"] is True and replay.json()["job_id"] == first.json()["job_id"]
            fresh_key = (await m.get(f"{BASE}/imports/{(await upload(m, key='key-spec-h-0002')).json()['job_id']}")).json()
            assert fresh_key["records_inserted"] == 0 and fresh_key["records_duplicate"] >= 1
            assert await db.payment_transactions.count_documents({}) == count
            refs = [t["txn_ref"] for t in await db.payment_transactions.find({"organization_id": ORG_A, "source_id": (await db.transaction_sources.find_one({"code": "SRC-UPI-A"}))["id"]}).to_list(100)]
            assert len(refs) == len(set(refs))
    run_db(body)


def test_I_audit_completeness(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await prime(m)
            logs = await db.audit_logs.find({"organization_id": ORG_A}).to_list(2000)
            assert logs
            for e in logs:
                assert e["actor"]["user_id"] and e["actor"]["role"] and e["at"] and e["event_type"] and e["stage"] and e["entity_type"] and e["entity_id"]
            count = lambda **f: db.audit_logs.count_documents({"organization_id": ORG_A, **f})  # noqa: E731
            assert await count(stage="VERIFY") == await db.verification_records.count_documents({"organization_id": ORG_A})
            assert await count(event_type="RECONCILE") == await db.reconciliation_records.count_documents({"organization_id": ORG_A})
            assert await count(event_type="EXCEPTION_OPENED") == await db.exceptions.count_documents({"organization_id": ORG_A})
            assert await count(event_type="RECOMMEND") == await db.recovery_recommendations.count_documents({"organization_id": ORG_A})
            assert {"VERIFY", "RECONCILE", "RECOMMEND"} <= {e["stage"] for e in logs}
            assert not floats_in([{k: v for k, v in e.items() if k not in ("at", "created_at", "updated_at")} for e in logs])
    run_db(body)


def test_J_exception_lifecycle(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m, client() as a:
            await login(m, "manager")
            await login(a, "agent")
            await prime(m)
            exc = next(e for e in (await m.get(f"{BASE}/exceptions", params={"limit": 50})).json()["items"] if e["borrower"]["borrower_ref"] == "BRW-002")
            eid = exc["id"]
            assert (await a.post(f"{BASE}/exceptions/{eid}/assign", json={"assignee_id": "x"})).status_code == 403
            agent_id = next(u["id"] for u in (await m.get(f"{BASE}/exceptions/assignees")).json()["items"] if u["role"] == "AGENT")
            assigned = await m.post(f"{BASE}/exceptions/{eid}/assign", json={"assignee_id": agent_id})
            assert assigned.status_code == 200 and assigned.json()["status"] == "ASSIGNED"
            assert (await m.post(f"{BASE}/exceptions/{eid}/resolve", json={"resolution_note": "", "evidence_refs": ["LED-1"]})).status_code == 422
            assert (await m.post(f"{BASE}/exceptions/{eid}/resolve", json={"resolution_note": "Lender confirmed the 500 rupee fee", "evidence_refs": []})).status_code == 422
            assert (await a.post(f"{BASE}/exceptions/{eid}/resolve", json={"resolution_note": "agent cannot do this", "evidence_refs": ["x"]})).status_code == 403
            done = await m.post(f"{BASE}/exceptions/{eid}/resolve", json={"resolution_note": "Lender confirmed the 500 rupee fee", "evidence_refs": ["LED-345002"]})
            assert done.status_code == 200 and done.json()["status"] == "RESOLVED"
            assert (await m.post(f"{BASE}/exceptions/{eid}/resolve", json={"resolution_note": "again once more", "evidence_refs": ["x"]})).status_code == 409
            events = await db.audit_logs.find({"entity_id": eid}).sort("at", 1).to_list(20)
            assert [e["event_type"] for e in events if e["event_type"] != "EXCEPTION_OPENED"] == ["EXCEPTION_ASSIGNED", "EXCEPTION_RESOLVED"]
            assert all(e["actor"]["user_id"] and e["stage"] == "RECONCILE" for e in events)
    run_db(body)


def test_agent_cannot_fetch_another_agents_borrower(run_db, monkeypatch):
    """Security check: a second agent in the same organisation owns BRW-004; agent A gets 404 on it, agent 2 sees it."""
    async def body(db):
        await prepare(db, monkeypatch)
        a2 = await add_agent(db, d.ORG_A, "agent.a2@test.fieldcollect", "test-agent-a2-pw")
        await db.borrowers.update_one({"id": bid("BRW-004")}, {"$set": {"assigned_agent_id": a2}})
        async with client() as m, client() as a, client() as x:
            await login(m, "manager")
            await prime(m)
            await login(a, "agent")
            assert (await x.post(f"{BASE}/auth/login", json={"email": "agent.a2@test.fieldcollect", "password": "test-agent-a2-pw"})).status_code == 200
            b4 = bid("BRW-004")
            assert (await x.get(f"{BASE}/borrowers/{b4}")).status_code == 200  # the owner can read it, so the 404 below is about ownership
            for path in (f"/borrowers/{b4}", f"/borrowers/{b4}/verification"):
                assert (await a.get(f"{BASE}{path}")).status_code == 404, path
            assert (await a.post(f"{BASE}/verification/run", json={"borrower_id": b4})).status_code == 404
            loan = (await x.get(f"{BASE}/borrowers/{b4}")).json()["loans"][0]["id"]
            assert (await a.get(f"{BASE}/loans/{loan}")).status_code == 404
            for doc in await db.payment_transactions.find({"organization_id": ORG_A, "borrower_ref_reported": "BRW-004"}).to_list(10):
                assert (await a.get(f"{BASE}/transactions/{doc['id']}")).status_code == 404
            for doc in await db.verification_records.find({"organization_id": ORG_A, "borrower_id": b4}).to_list(10):
                assert (await a.get(f"{BASE}/verification/{doc['id']}")).status_code == 404
            refs = {i["borrower_ref"] for i in (await a.get(f"{BASE}/borrowers", params={"limit": 100})).json()["items"]}
            assert refs == {"BRW-001", "BRW-002", "BRW-003"}
            blob = str((await a.get(f"{BASE}/transactions", params={"limit": 100})).json()) + str((await a.get(f"{BASE}/recommendations")).json()) + str((await a.get(f"{BASE}/cases")).json())
            assert "BRW-004" not in blob and b4 not in blob
    run_db(body)
