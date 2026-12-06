import json
from pathlib import Path

import pytest
from pymongo.errors import DuplicateKeyError

from app.core import config
from database.seed import data as d
from tests.test_auth import BASE, client, login, prepare

SAMPLE = Path(__file__).resolve().parents[1] / "database" / "sample_files" / "sample_upload.csv"
REFS = ["BRW-001", "BRW-002", "BRW-003", "BRW-004", "BRW-005", "BRW-006"]
EXPECTED = {"BRW-001": ["VERIFIED"], "BRW-002": ["VERIFIED"], "BRW-003": ["VERIFIED"], "BRW-004": ["PENDING_CONFIRMATION"], "BRW-005": ["DUPLICATE", "DUPLICATE"], "BRW-006": ["STALE_DATA"]}


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)
    yield


def bid(ref, org="A"):
    return d.sid("borrower", org, ref)


async def run(c, ref, org="A"):
    r = await c.post(f"{BASE}/verification/run", json={"borrower_id": bid(ref, org)})
    assert r.status_code == 200, r.text
    return r.json()


async def upload(c, name="sample_upload.csv", content=None, key="key-sample-0001", source="SRC-UPI-A"):
    data = content if content is not None else SAMPLE.read_bytes()
    return await c.post(f"{BASE}/imports", files={"file": (name, data)}, data={"source_code": source}, headers={"Idempotency-Key": key})


def floats_in(value):
    if isinstance(value, float):
        return True
    if isinstance(value, dict):
        return any(floats_in(v) for v in value.values())
    if isinstance(value, list):
        return any(floats_in(v) for v in value)
    return False


def test_seeded_borrowers_map_to_expected_statuses_with_audit(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            all_results = []
            for ref in REFS:
                out = await run(m, ref)
                assert sorted(r["status"] for r in out["results"]) == sorted(EXPECTED[ref]), (ref, out["results"])
                for r in out["results"]:
                    assert len(r["checks"]) == 10 and all(set(c) == {"name", "passed", "detail"} for c in r["checks"])
                    assert (r["status"] == "VERIFIED") == (r["failed_checks"] == []) and r["explanation"] and r["is_simulated"] is True
                all_results += out["results"]
            assert not floats_in(all_results)
            records = await db.verification_records.find({}, {"_id": 0}).to_list(100)
            assert len(records) == len(all_results) == 7
            for r in all_results:
                audit = await db.audit_logs.find_one({"event_type": "VERIFY", "entity_id": r["verification_id"]})
                assert audit and audit["stage"] == "VERIFY" and audit["after"]["status"] == r["status"] and audit["organization_id"] == d.org_id("A")
            by_ref = {r["borrower_ref"]: r for r in all_results}
            assert [c["name"] for c in by_ref["BRW-006"]["checks"] if not c["passed"]] == ["freshness"]
            assert [c["name"] for c in by_ref["BRW-004"]["checks"] if not c["passed"]] == ["source_status"]
            assert "duplicate_check" in next(r for r in all_results if r["status"] == "DUPLICATE")["failed_checks"]
            b = await run(m, "BRW-001")  # a re-run appends a new record and never overwrites
            assert await db.verification_records.count_documents({}) == 8 and b["results"][0]["verification_id"] != by_ref["BRW-001"]["verification_id"]
            assert await db.audit_logs.count_documents({"event_type": "VERIFY"}) == 8

    run_db(body)


def test_gateway_success_never_touches_ledger_or_balances(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        snap = lambda: db.loan_accounts.find({}, {"_id": 0}).sort("loan_ref", 1).to_list(50)  # noqa: E731
        before = (await snap(), await db.ledger_entries.find({}, {"_id": 0}).sort("ledger_ref", 1).to_list(50))
        async with client() as m:
            await login(m, "manager")
            first = (await run(m, "BRW-001"))["results"][0]
            assert first["status"] == "VERIFIED"
            assert not any("ledger" in k or "balance" in k for k in first)  # verification output carries no ledger or balance fields
            assert (await upload(m)).status_code == 202
            for ref in REFS:
                await run(m, ref)
        after = (await snap(), await db.ledger_entries.find({}, {"_id": 0}).sort("ledger_ref", 1).to_list(50))
        assert before == after
        assert await db.ledger_entries.count_documents({"utr": "412345678901"}) == 0  # BRW-001's gateway payment is still not in the lender ledger

    run_db(body)


def test_import_counts_rejections_idempotency_and_raw_payload(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            r = await upload(m)
            assert r.status_code == 202 and r.json()["status"] == "QUEUED" and r.json()["replayed"] is False
            job_id = r.json()["job_id"]
            job = (await m.get(f"{BASE}/imports/{job_id}")).json()
            assert job["status"] == "DONE" and (job["records_total"], job["records_inserted"], job["records_duplicate"], job["records_rejected"]) == (4, 2, 1, 1)
            assert job["rejected_report"] == [{"row": 3, "txn_ref": "856789012345", "reason": job["rejected_report"][0]["reason"]}] and "invalid amount" in job["rejected_report"][0]["reason"]
            doc = await db.payment_transactions.find_one({"txn_ref": "745612389012"})
            assert doc["raw_payload"] == {"txn_ref": "745612389012", "loan_ref": "LN-1003", "borrower_ref": "BRW-003", "amount": "6200.00", "mode": "UPI", "status": "SUCCESS", "txn_at": "2026-12-04T09:30:00+05:30"}
            assert doc["amount_paise"] == 620000 and doc["import_job_id"] == job_id
            count = await db.payment_transactions.count_documents({})
            replay = await upload(m)  # same key, same file
            assert replay.status_code == 202 and replay.json()["job_id"] == job_id and replay.json()["replayed"] is True
            assert await db.payment_transactions.count_documents({}) == count and await db.import_jobs.count_documents({"idempotency_key": "key-sample-0001"}) == 1
            again = (await upload(m, key="key-sample-0002")).json()  # same file, new key: nothing new may be inserted
            second = (await m.get(f"{BASE}/imports/{again['job_id']}")).json()
            assert (second["records_inserted"], second["records_duplicate"], second["records_rejected"]) == (0, 3, 1) and await db.payment_transactions.count_documents({}) == count
            conflict = await upload(m, content=SAMPLE.read_bytes() + b"\n", key="key-sample-0001")
            assert conflict.status_code == 409 and conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
            other_source = await upload(m, key="key-sample-0001", source="SRC-UPI-B")  # same key and file, different source
            assert other_source.status_code == 409 and other_source.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
            listing = (await m.get(f"{BASE}/imports")).json()["items"]
            assert {j["id"] for j in listing} >= {job_id, again["job_id"]}
            assert await db.audit_logs.count_documents({"event_type": {"$in": ["IMPORT_CREATED", "IMPORT_COMPLETED"]}}) == 4

    run_db(body)


def test_import_validation_errors(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            no_key = await m.post(f"{BASE}/imports", files={"file": ("a.csv", SAMPLE.read_bytes())}, data={"source_code": "SRC-UPI-A"})
            assert no_key.status_code == 400 and no_key.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
            assert (await upload(m, name="a.txt", key="key-val-000001")).json()["error"]["code"] == "INVALID_FILE"
            assert (await upload(m, name="a.csv", content=b"", key="key-val-000002")).json()["error"]["code"] == "INVALID_FILE"
            big = await upload(m, name="a.csv", content=b"x" * 1_048_577, key="key-val-000003")
            assert big.status_code == 413 and big.json()["error"]["code"] == "FILE_TOO_LARGE"
            assert (await upload(m, name="a.json", content=b"{nope", key="key-val-000004")).json()["error"]["code"] == "INVALID_FILE"
            assert (await upload(m, name="a.json", content=b'{"a": 1}', key="key-val-000005")).json()["error"]["code"] == "INVALID_FILE"
            schema = await upload(m, name="a.csv", content=b"txn_ref,amount\n123,5\n", key="key-val-000006")
            assert schema.status_code == 422 and schema.json()["error"]["code"] == "INVALID_SCHEMA" and "loan_ref" in schema.json()["error"]["message"]
            assert (await upload(m, key="key-val-000007", source="SRC-NOPE")).status_code == 404
            assert (await upload(m, key="short")).json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
            await db.transaction_sources.update_one({"code": "SRC-UPI-A"}, {"$set": {"is_simulated": False}})
            assert (await upload(m, key="key-val-000008")).json()["error"]["code"] == "SOURCE_NOT_SIMULATED"
            assert await db.import_jobs.count_documents({"idempotency_key": {"$regex": "^key-val"}}) == 0  # invalid uploads never create a job

    run_db(body)


def test_csv_raw_payload_keeps_original_whitespace(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        csv_text = b"txn_ref,loan_ref,borrower_ref,amount,mode,status,txn_at\n  670602676788 ,LN-1003,BRW-003, 6200.00 ,upi,success,2026-12-04T09:30:00+05:30\n"
        async with client() as m:
            await login(m, "manager")
            job = (await upload(m, content=csv_text, key="key-whitespace-1")).json()
            assert (await m.get(f"{BASE}/imports/{job['job_id']}")).json()["records_inserted"] == 1
            doc = await db.payment_transactions.find_one({"txn_ref": "670602676788"})
            assert doc["raw_payload"]["txn_ref"] == "  670602676788 " and doc["raw_payload"]["amount"] == " 6200.00 " and doc["raw_payload"]["mode"] == "upi"
            assert doc["mode"] == "UPI" and doc["amount_paise"] == 620000

    run_db(body)


def test_json_import_bad_utr_is_failed_and_numeric_amounts(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        rows = {"records": [
            {"txn_ref": "123", "loan_ref": "LN-1001", "borrower_ref": "BRW-001", "amount": "1000.00", "mode": "UPI", "status": "SUCCESS", "txn_at": "2026-12-04T09:30:00Z"},
            {"txn_ref": "999888777666", "loan_ref": "LN-1001", "borrower_ref": "BRW-001", "amount": 1000.5, "mode": "UPI", "status": "SUCCESS", "txn_at": "2026-12-04T09:30:00Z"},
            {"txn_ref": "555444333222", "loan_ref": "LN-1001", "borrower_ref": "BRW-001", "amount": 1200, "mode": "UPI", "status": "SUCCESS", "txn_at": "2026-12-04T09:30:00Z"},
        ]}
        async with client() as m:
            await login(m, "admin")  # admins may import
            job = (await upload(m, name="x.json", content=json.dumps(rows).encode(), key="key-json-00001")).json()
            done = (await m.get(f"{BASE}/imports/{job['job_id']}")).json()
            assert (done["records_inserted"], done["records_rejected"]) == (2, 1) and "floating-point" in done["rejected_report"][0]["reason"]
            await login(m, "manager")
            txns = (await m.get(f"{BASE}/transactions", params={"borrower_id": bid("BRW-001")})).json()["items"]
            bad = next(t for t in txns if t["txn_ref"] == "123")
            out = (await m.post(f"{BASE}/verification/run", json={"txn_ids": [bad["id"]]})).json()["results"][0]
            assert out["status"] == "FAILED" and "utr_format" in out["failed_checks"]
            assert [c["name"] for c in out["checks"] if not c["passed"]] == ["utr_format"]

    run_db(body)


def test_bad_utr_from_csv_sample_is_failed(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            await upload(m)
            bad = await db.payment_transactions.find_one({"txn_ref": "8123"})
            r = (await m.post(f"{BASE}/verification/run", json={"txn_ids": [bad["id"]]})).json()
            assert r["results"][0]["status"] == "FAILED" and r["counts_by_status"] == {"FAILED": 1}
            good = await db.payment_transactions.find_one({"txn_ref": "745612389012"})
            assert (await m.post(f"{BASE}/verification/run", json={"txn_ids": [good["id"]]})).json()["results"][0]["status"] == "VERIFIED"

    run_db(body)


def test_roles_scope_and_tenant_isolation(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as a:
            await login(a, "agent")
            assert (await run(a, "BRW-001"))["count"] == 1
            assert (await a.post(f"{BASE}/verification/run", json={"borrower_id": bid("BRW-004")})).status_code == 404
            assert (await a.post(f"{BASE}/verification/run", json={"borrower_id": bid("BRW-B01", "B")})).status_code == 404
            other = await db.payment_transactions.find_one({"txn_ref": "NACH20261204004"})
            assert (await a.post(f"{BASE}/verification/run", json={"txn_ids": [other["id"]]})).status_code == 404
            assert (await a.get(f"{BASE}/borrowers/{bid('BRW-004')}/verification")).status_code == 404
            mine = (await a.get(f"{BASE}/transactions")).json()
            assert {t["borrower_ref_reported"] for t in mine["items"]} == {"BRW-001", "BRW-002", "BRW-003"}
            assert (await a.post(f"{BASE}/imports", files={"file": ("a.csv", b"x")}, data={"source_code": "SRC-UPI-A"}, headers={"Idempotency-Key": "key-agent-0001"})).status_code == 403
            assert (await a.get(f"{BASE}/imports")).status_code == 403
        async with client() as m:
            await login(m, "manager")
            rec = (await run(m, "BRW-004"))["results"][0]
            assert (await m.get(f"{BASE}/verification/{rec['verification_id']}")).json()["status"] == "PENDING_CONFIRMATION"
            assert (await m.post(f"{BASE}/verification/run", json={"borrower_id": bid("BRW-B01", "B")})).status_code == 404
            assert (await m.post(f"{BASE}/verification/run", json={"borrower_id": bid("BRW-001"), "txn_ids": ["x"]})).status_code == 422
            assert (await m.post(f"{BASE}/verification/run", json={})).status_code == 422
            assert (await m.post(f"{BASE}/verification/run", json={"txn_ids": ["nope"]})).status_code == 404
            assert (await m.post(f"{BASE}/imports", files={"file": ("a.csv", SAMPLE.read_bytes())}, data={"source_code": "SRC-UPI-B1"}, headers={"Idempotency-Key": "key-cross-org-1"})).status_code == 404
        async with client() as ad:
            await login(ad, "admin")
            assert (await ad.post(f"{BASE}/verification/run", json={"borrower_id": bid("BRW-001")})).status_code == 403
        async with client() as b:
            await login(b, "manager_b")
            assert (await b.get(f"{BASE}/verification/{rec['verification_id']}")).status_code == 404
            assert (await b.get(f"{BASE}/borrowers/{bid('BRW-001')}/verification")).status_code == 404
            assert (await run(b, "BRW-B01", "B"))["results"][0]["status"] == "VERIFIED"
        async with client() as anon:
            for method, path in (("POST", "/verification/run"), ("GET", "/transactions"), ("GET", "/imports"), ("GET", f"/borrowers/{bid('BRW-001')}/verification"), ("GET", "/verification/x")):
                assert (await anon.request(method, BASE + path)).status_code == 401, path

    run_db(body)


def test_borrower_views_reflect_verification(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            before = (await m.get(f"{BASE}/borrowers/{bid('BRW-005')}/verification")).json()
            assert before["overall_status"] == "UNVERIFIED" and len(before["transactions"]) == 2 and all(t["verification"] is None for t in before["transactions"])
            for ref in REFS:
                await run(m, ref)
            after = (await m.get(f"{BASE}/borrowers/{bid('BRW-005')}/verification")).json()
            assert after["overall_status"] == "DUPLICATE" and {t["verification"]["status"] for t in after["transactions"]} == {"DUPLICATE"}
            assert all(t["source"]["is_simulated"] for t in after["transactions"]) and not floats_in(after)
            items = {i["borrower_ref"]: i["verification_status"] for i in (await m.get(f"{BASE}/borrowers")).json()["items"]}
            assert items["BRW-001"] == "VERIFIED" and items["BRW-005"] == "DUPLICATE" and items["BRW-006"] == "STALE_DATA" and items["BRW-004"] == "PENDING_CONFIRMATION"
            filtered = [i["borrower_ref"] for i in (await m.get(f"{BASE}/borrowers", params={"verification": "STALE_DATA"})).json()["items"]]
            assert filtered == ["BRW-006"]
            three = (await m.get(f"{BASE}/borrowers/{bid('BRW-006')}")).json()
            assert three["latest_verification"]["status"] == "STALE_DATA"

    run_db(body)


def test_source_down_and_stale_cases(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        await db.transaction_sources.update_one({"code": "SRC-UPI-A"}, {"$set": {"status": "DOWN"}})
        async with client() as m:
            await login(m, "manager")
            out = (await run(m, "BRW-001"))["results"][0]
            assert out["status"] == "UNVERIFIED" and out["failed_checks"] == ["source_availability"]
            await db.transaction_sources.update_one({"code": "SRC-UPI-A"}, {"$set": {"status": "ACTIVE", "last_sync_at": None}})
            assert (await run(m, "BRW-001"))["results"][0]["status"] == "UNVERIFIED"

    run_db(body)


def test_unique_indexes_for_transactions_and_imports(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        txn = await db.payment_transactions.find_one({}, {"_id": 0})
        with pytest.raises(DuplicateKeyError):
            await db.payment_transactions.insert_one({**txn, "id": "other-id"})
        job = await db.import_jobs.find_one({}, {"_id": 0})
        with pytest.raises(DuplicateKeyError):
            await db.import_jobs.insert_one({**job, "id": "other-job"})

    run_db(body)
