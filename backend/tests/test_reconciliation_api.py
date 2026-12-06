import pytest

from app.core import config
from database.seed import data as d
from tests.test_auth import BASE, client, login, prepare
from tests.test_verification_api import bid, floats_in


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)


async def run_all(m):
    r = await m.post(f"{BASE}/reconciliation/run", json={})
    assert r.status_code == 200, r.text
    return r.json()


async def exceptions(m, **params):
    return (await m.get(f"{BASE}/exceptions", params=params)).json()


def by_ref(out):
    return {r["borrower"]["borrower_ref"]: r for r in out["records"]}


def test_seeded_scenarios_reproduce_exactly(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        txn_count = await db.payment_transactions.count_documents({})
        ledger_before = await db.ledger_entries.find({}, {"_id": 0}).sort("ledger_ref", 1).to_list(50)
        loans_before = await db.loan_accounts.find({}, {"_id": 0}).sort("loan_ref", 1).to_list(50)
        async with client() as m:
            await login(m, "manager")
            out = await run_all(m)
            recs = by_ref(out)
            assert out["count"] == 7 and out["exceptions_opened_count"] == 4 and out["exceptions_existing"] == 0
            assert {k: recs[k]["status"] for k in ("BRW-001", "BRW-002", "BRW-003", "BRW-004", "BRW-006")} == {"BRW-001": "NOT_IN_LEDGER", "BRW-002": "MISMATCH", "BRW-003": "MATCHED", "BRW-004": "NOT_IN_LEDGER", "BRW-006": "MATCHED"}
            assert sorted(r["status"] for r in out["records"] if r["borrower"]["borrower_ref"] == "BRW-005") == ["MATCHED", "MISMATCH"]  # the counted payment and its duplicate copy
            listed = await exceptions(m)
            assert listed["total"] == 4 and listed["summary"] == {"OPEN": 4, "ASSIGNED": 0, "RESOLVED": 0}
            found = {(e["borrower"]["borrower_ref"], e["exception_type"]): e for e in listed["items"]}
            assert set(found) == {("BRW-001", "PAYMENT_NOT_IN_LEDGER"), ("BRW-002", "AMOUNT_DIFFERENCE"), ("BRW-005", "DUPLICATE_REFERENCE"), ("BRW-006", "STALE_SOURCE")}
            assert found[("BRW-001", "PAYMENT_NOT_IN_LEDGER")]["source_amount_paise"] == 850000 and found[("BRW-001", "PAYMENT_NOT_IN_LEDGER")]["ledger_amount_paise"] is None
            amount = found[("BRW-002", "AMOUNT_DIFFERENCE")]
            assert amount["diff_paise"] == 50000 and (amount["source_amount_paise"], amount["ledger_amount_paise"]) == (1200000, 1150000) and amount["txn_ref"] == "523456789012"
            assert recs["BRW-002"]["diff_paise"] == 50000 and recs["BRW-002"]["match_confidence"] == "EXACT"
            assert recs["BRW-003"]["status"] == "MATCHED" and recs["BRW-003"]["balance_state"] == "PROVISIONAL" and recs["BRW-003"]["allocation"] == "PROVISIONAL" and recs["BRW-003"]["diff_paise"] == 0
            assert recs["BRW-004"]["status"] == "NOT_IN_LEDGER" and "deferred" in recs["BRW-004"]["notes"]
            assert recs["BRW-006"]["status"] == "MATCHED" and found[("BRW-006", "STALE_SOURCE")]["txn_ref"] == "706789012345"
            assert recs["BRW-001"]["balance"]["difference_paise"] == recs["BRW-001"]["balance"]["source_reported_paise"] - recs["BRW-001"]["balance"]["lender_confirmed_paise"] == -850000
            dup = found[("BRW-005", "DUPLICATE_REFERENCE")]
            assert dup["txn_ref"] == "634567890123" and await db.payment_transactions.count_documents({"txn_ref": "634567890123"}) == 2  # no extra payment row
            assert await db.payment_transactions.count_documents({}) == txn_count
            assert await db.ledger_entries.find({}, {"_id": 0}).sort("ledger_ref", 1).to_list(50) == ledger_before  # reconciliation never writes the ledger
            assert await db.loan_accounts.find({}, {"_id": 0}).sort("loan_ref", 1).to_list(50) == loans_before
            assert not floats_in(out) and not floats_in(listed)
            assert await db.audit_logs.count_documents({"event_type": "RECONCILE"}) == 7 and await db.audit_logs.count_documents({"event_type": "EXCEPTION_OPENED"}) == 4
            assert await db.exceptions.count_documents({"organization_id": d.org_id("B")}) == 0

    run_db(body)


def test_rerun_appends_records_but_never_duplicates_open_exceptions(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await run_all(m)
            again = await run_all(m)
            assert again["exceptions_opened_count"] == 0 and again["exceptions_existing"] == 4
            assert await db.exceptions.count_documents({}) == 4 and await db.reconciliation_records.count_documents({}) == 14
            one = (await m.post(f"{BASE}/reconciliation/run", json={"borrower_id": bid("BRW-002")})).json()
            assert one["count"] == 1 and await db.exceptions.count_documents({}) == 4
            listing = (await m.get(f"{BASE}/reconciliation")).json()
            assert listing["total"] == 7  # latest record per payment
            assert [i["borrower"]["borrower_ref"] for i in (await m.get(f"{BASE}/reconciliation", params={"status": "MATCHED"})).json()["items"]] != []
            rec = (await m.get(f"{BASE}/reconciliation/{listing['items'][0]['id']}")).json()
            assert rec["comparison"] and rec["txn"]["source"]["is_simulated"] is True

    run_db(body)


def test_exception_detail_shows_matched_and_differing_fields(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await run_all(m)
            exc = next(e for e in (await exceptions(m))["items"] if e["exception_type"] == "AMOUNT_DIFFERENCE")
            detail = (await m.get(f"{BASE}/exceptions/{exc['id']}")).json()
            rows = {r["key"]: r for r in detail["reconciliation"]["comparison"]}
            assert rows["reference"]["state"] == "MATCH" and rows["amount"]["state"] == "DIFFERENT" and rows["loan"]["state"] == "MATCH" and rows["date"]["state"] == "MATCH"
            assert (rows["amount"]["source_value"], rows["amount"]["ledger_value"]) == (1200000, 1150000)
            assert detail["reconciliation"]["ledger"]["ledger_ref"] and detail["history"][0]["event_type"] == "EXCEPTION_OPENED"
            nl = next(e for e in (await exceptions(m))["items"] if e["exception_type"] == "PAYMENT_NOT_IN_LEDGER")
            missing = (await m.get(f"{BASE}/exceptions/{nl['id']}")).json()["reconciliation"]
            assert missing["ledger"] is None and {r["state"] for r in missing["comparison"]} == {"MISSING"}
            assert (await m.get(f"{BASE}/exceptions/nope")).status_code == 404
            assert [e["exception_type"] for e in (await exceptions(m, type="STALE_SOURCE"))["items"]] == ["STALE_SOURCE"]
            assert (await m.get(f"{BASE}/exceptions", params={"type": "BOGUS"})).status_code == 422

    run_db(body)


def test_assign_and_resolve_rules_audit_and_no_reopen(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        agent = await db.users.find_one({"email": "agent@demo.fieldcollect"})
        outsider = await db.users.find_one({"email": "manager.b@demo.fieldcollect"})
        async with client() as m:
            await login(m, "manager")
            await run_all(m)
            exc = next(e for e in (await exceptions(m))["items"] if e["exception_type"] == "AMOUNT_DIFFERENCE")
            url = f"{BASE}/exceptions/{exc['id']}"
            assert (await m.get(f"{BASE}/exceptions/assignees")).json()["items"][0]["full_name"]
            assert (await m.post(f"{url}/assign", json={"assignee_id": outsider["id"]})).status_code == 422  # another organisation's user
            assert (await m.post(f"{url}/assign", json={"assignee_id": "nobody"})).status_code == 422
            ok = await m.post(f"{url}/assign", json={"assignee_id": agent["id"]})
            assert ok.status_code == 200 and ok.json()["status"] == "ASSIGNED" and ok.json()["assigned_to"]["id"] == agent["id"]
            for bad in ({}, {"resolution_note": "Checked the bank statement"}, {"evidence_refs": ["LED-1"]}, {"resolution_note": "Checked the bank statement", "evidence_refs": []},
                        {"resolution_note": "Checked the bank statement", "evidence_refs": ["  "]}, {"resolution_note": "   ", "evidence_refs": ["LED-1"]}, {"resolution_note": "ok", "evidence_refs": ["LED-1"]},
                        {"resolution_note": "Checked the bank statement", "evidence_refs": ["LED-1"], "status": "RESOLVED"}):
                r = await m.post(f"{url}/resolve", json=bad)
                assert r.status_code == 422, bad
            assert (await exceptions(m, status="RESOLVED"))["total"] == 0 and (await m.get(url)).json()["status"] == "ASSIGNED"
            done = await m.post(f"{url}/resolve", json={"resolution_note": "Source over-reported by Rs 500; lender confirmed the ledger figure.", "evidence_refs": ["LED-" + "x", "bank statement 04 Dec p.2"]})
            assert done.status_code == 200 and done.json()["status"] == "RESOLVED" and done.json()["resolved_by"]["full_name"] == "Demo Manager A" and len(done.json()["evidence_refs"]) == 2
            assert (await m.post(f"{url}/resolve", json={"resolution_note": "Again please", "evidence_refs": ["x"]})).status_code == 409
            assert (await m.post(f"{url}/assign", json={"assignee_id": agent["id"]})).status_code == 409
            events = {e["event_type"]: e async for e in db.audit_logs.find({"entity_id": exc["id"]})}
            assert set(events) == {"EXCEPTION_OPENED", "EXCEPTION_ASSIGNED", "EXCEPTION_RESOLVED"}
            assert events["EXCEPTION_ASSIGNED"]["before"]["status"] == "OPEN" and events["EXCEPTION_ASSIGNED"]["after"]["assigned_to"] == agent["id"]
            assert events["EXCEPTION_RESOLVED"]["after"]["resolution_note"].startswith("Source over-reported") and events["EXCEPTION_RESOLVED"]["after"]["evidence_refs"][0] == "LED-x"
            assert events["EXCEPTION_RESOLVED"]["actor"]["user_id"] != events["EXCEPTION_ASSIGNED"]["after"]["assigned_to"]
            again = await run_all(m)  # same facts: a resolved exception is not reopened
            assert again["exceptions_already_resolved"] == 1 and (await exceptions(m))["total"] == 4
            await db.ledger_entries.update_one({"utr": "523456789012"}, {"$set": {"amount_paise": 1100000}})  # facts change: ledger now differs by Rs 1,000
            changed = await run_all(m)
            assert changed["exceptions_opened_count"] == 1
            new = next(e for e in (await exceptions(m, status="OPEN"))["items"] if e["exception_type"] == "AMOUNT_DIFFERENCE")
            assert new["diff_paise"] == 100000 and new["id"] != exc["id"]
            assert (await exceptions(m))["summary"] == {"OPEN": 4, "ASSIGNED": 0, "RESOLVED": 1}

    run_db(body)


def test_agent_cannot_view_assign_or_resolve_and_tenants_are_isolated(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        agent = await db.users.find_one({"email": "agent@demo.fieldcollect"})
        async with client() as m:
            await login(m, "manager")
            await run_all(m)
            exc = (await exceptions(m))["items"][0]
        async with client() as a:
            await login(a, "agent")
            assert (await a.post(f"{BASE}/exceptions/{exc['id']}/assign", json={"assignee_id": agent["id"]})).status_code == 403
            assert (await a.post(f"{BASE}/exceptions/{exc['id']}/resolve", json={"resolution_note": "Agent tries to close", "evidence_refs": ["x"]})).status_code == 403
            for method, path in (("GET", "/exceptions"), ("GET", f"/exceptions/{exc['id']}"), ("POST", "/reconciliation/run"), ("GET", "/reconciliation"), ("GET", "/exceptions/assignees")):
                assert (await a.request(method, BASE + path, **({"json": {}} if method == "POST" else {}))).status_code == 403, path
        assert (await db.exceptions.find_one({"id": exc["id"]}))["status"] == "OPEN"
        async with client() as anon:
            assert (await anon.get(f"{BASE}/exceptions")).status_code == 401
            assert (await anon.post(f"{BASE}/exceptions/{exc['id']}/resolve", json={})).status_code == 401
        async with client() as ad:
            await login(ad, "admin")
            assert (await ad.get(f"{BASE}/exceptions")).json()["total"] == 4  # admins hold exceptions.manage
            assert (await ad.post(f"{BASE}/exceptions/{exc['id']}/assign", json={"assignee_id": agent["id"]})).status_code == 200
        async with client() as b:
            await login(b, "manager_b")
            assert (await exceptions(b))["total"] == 0
            assert (await b.get(f"{BASE}/exceptions/{exc['id']}")).status_code == 404
            assert (await b.post(f"{BASE}/exceptions/{exc['id']}/resolve", json={"resolution_note": "Not my tenant", "evidence_refs": ["x"]})).status_code == 404
            assert (await b.post(f"{BASE}/reconciliation/run", json={"borrower_id": bid("BRW-001")})).status_code == 404
            out = await run_all(b)
            assert out["count"] == 1 and out["records"][0]["status"] == "MATCHED" and out["exceptions_opened_count"] == 0 and out["records"][0]["borrower"]["borrower_ref"] == "BRW-B01"
            assert await db.reconciliation_records.count_documents({"organization_id": d.org_id("B")}) == 1  # org B's run wrote only org B records
            a_record = await db.reconciliation_records.find_one({"organization_id": d.org_id("A")})
            assert (await b.get(f"{BASE}/reconciliation/{a_record['id']}")).status_code == 404

    run_db(body)


def test_fuzzy_match_and_allocation_rules_through_the_api(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        await db.ledger_entries.update_one({"utr": "303456789001"}, {"$set": {"utr": "999000111222"}})  # lender recorded another reference
        await db.organizations.update_one({"id": d.org_id("A")}, {"$set": {"config.allocation_rules": {"mode": "EMI_MULTIPLES"}}})
        async with client() as m:
            await login(m, "manager")
            out = by_ref(await run_all(m))
            assert out["BRW-003"]["match_confidence"] == "FUZZY" and out["BRW-003"]["match_type"] == "DATE_AMOUNT" and out["BRW-003"]["status"] == "MATCHED"
            assert out["BRW-001"]["allocation"] == "UNKNOWN" and out["BRW-001"]["balance_state"] == "PROVISIONAL"  # unmatched payment cannot be allocated
            assert out["BRW-003"]["allocation"] == "ALLOCATED" and out["BRW-003"]["balance_state"] == "CONFIRMED"  # rule data present, payment allocated, balances agree
            kinds = {(e["borrower"]["borrower_ref"], e["exception_type"]) for e in (await exceptions(m))["items"]}
            assert ("BRW-003", "PAYMENT_NOT_IN_LEDGER") not in kinds and ("BRW-002", "ALLOCATION_UNKNOWN") not in kinds

    run_db(body)


def test_unknown_ids_and_lost_races_return_clean_errors(run_db, monkeypatch):
    import asyncio

    async def body(db):
        await prepare(db, monkeypatch)
        agent = await db.users.find_one({"email": "agent@demo.fieldcollect"})
        async with client() as m:
            await login(m, "manager")
            assert (await m.post(f"{BASE}/reconciliation/run", json={"borrower_id": "nope"})).status_code == 404
            assert (await m.post(f"{BASE}/exceptions/nope/assign", json={"assignee_id": agent["id"]})).status_code == 404
            assert (await m.post(f"{BASE}/exceptions/nope/resolve", json={"resolution_note": "Does not exist", "evidence_refs": ["x"]})).status_code == 404
            assert (await m.get(f"{BASE}/reconciliation/nope")).status_code == 404
            await run_all(m)
            exc = (await exceptions(m))["items"][0]
            payload = {"resolution_note": "Two people resolve at once", "evidence_refs": ["LED-1"]}
            first, second = await asyncio.gather(m.post(f"{BASE}/exceptions/{exc['id']}/resolve", json=payload), m.post(f"{BASE}/exceptions/{exc['id']}/resolve", json=payload))
            assert sorted([first.status_code, second.status_code]) == [200, 409]
            assert await db.audit_logs.count_documents({"entity_id": exc["id"], "event_type": "EXCEPTION_RESOLVED"}) == 1
            assert (await db.exceptions.find_one({"id": exc["id"]}))["status"] == "RESOLVED"
            other = (await exceptions(m, status="OPEN"))["items"][0]
            await db.exceptions.update_one({"id": other["id"]}, {"$set": {"status": "RESOLVED"}})  # resolved by someone else just before the assign lands
            assert (await m.post(f"{BASE}/exceptions/{other['id']}/assign", json={"assignee_id": agent["id"]})).status_code == 409
            assert (await db.exceptions.find_one({"id": other["id"]}))["status"] == "RESOLVED"

    run_db(body)
