# Step 6 live (public URL) verification engine + transaction import regression tests.
# Mutations: appends verification_records/audit rows; import tests create TEST rows that are deleted by id at the end.
import io
import json
import uuid

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

pytestmark = pytest.mark.usefixtures("live_db_lock")

FE_ENV = dotenv_values("/app/frontend/.env")
BE_ENV = dotenv_values("/app/backend/.env")
API = f"{FE_ENV['REACT_APP_BACKEND_URL'].rstrip('/')}/api/v1"
CREDS = {
    "MANAGER": ("manager@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
    "AGENT": ("agent@demo.fieldcollect", BE_ENV["SEED_PASSWORD_AGENT"]),
    "ADMIN": ("admin@demo.fieldcollect", BE_ENV["SEED_PASSWORD_ADMIN"]),
    "MANAGER_B": ("manager.b@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
}
EXPECTED = {"BRW-001": ["VERIFIED"], "BRW-002": ["VERIFIED"], "BRW-003": ["VERIFIED"], "BRW-004": ["PENDING_CONFIRMATION"],
            "BRW-005": ["DUPLICATE", "DUPLICATE"], "BRW-006": ["STALE_DATA"]}
SAMPLE = "/app/backend/database/sample_files/sample_upload.csv"
CREATED_JOBS: list[str] = []


def _db():
    return MongoClient(BE_ENV["MONGO_URL"])[BE_ENV["DB_NAME"]]


def _login(key):
    s = requests.Session()
    email, pw = CREDS[key]
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    assert r.status_code == 200, r.text
    return s


def _no_floats(obj, path="$"):
    if isinstance(obj, float):
        raise AssertionError(f"float at {path}: {obj}")
    if isinstance(obj, dict):
        for k, v in obj.items():
            _no_floats(v, f"{path}.{k}")
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            _no_floats(v, f"{path}[{i}]")


@pytest.fixture(scope="module")
def s():
    return {k: _login(k) for k in CREDS}


@pytest.fixture(scope="module")
def ids(s):
    r = s["MANAGER"].get(f"{API}/borrowers", params={"limit": 50}, timeout=30)
    ids = {i["borrower_ref"]: i["id"] for i in r.json()["items"]}
    rb = s["MANAGER_B"].get(f"{API}/borrowers", timeout=30)
    ids.update({i["borrower_ref"]: i["id"] for i in rb.json()["items"]})
    return ids


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    db = _db()
    if CREATED_JOBS:
        txn_ids = [t["id"] for t in db.payment_transactions.find({"import_job_id": {"$in": CREATED_JOBS}}, {"id": 1})]
        db.verification_records.delete_many({"txn_id": {"$in": txn_ids}}) if txn_ids else None
        db.payment_transactions.delete_many({"import_job_id": {"$in": CREATED_JOBS}})
        db.import_jobs.delete_many({"id": {"$in": CREATED_JOBS}})


def _run(sess, **body):
    return sess.post(f"{API}/verification/run", json=body, timeout=60)


# --- Verification of seeded borrowers (manager)
def test_seeded_statuses_checks_audit_and_no_floats(s, ids):
    db = _db()
    ledger_before = list(db.ledger_entries.find({}, {"_id": 0}).sort("id", 1))
    loans_before = list(db.loan_accounts.find({}, {"_id": 0}).sort("id", 1))
    audit_before = db.audit_logs.count_documents({"event_type": "VERIFY"})
    vr_before = db.verification_records.count_documents({})
    total = 0
    for ref, expected in EXPECTED.items():
        r = _run(s["MANAGER"], borrower_id=ids[ref])
        assert r.status_code == 200, r.text
        body = r.json()
        _no_floats(body)
        assert sorted(x["status"] for x in body["results"]) == sorted(expected), (ref, [(x["txn_ref"], x["status"], x["failed_checks"]) for x in body["results"]])
        for res in body["results"]:
            assert len(res["checks"]) == 10 and {c.keys() >= {"name", "passed", "detail"} for c in res["checks"]} == {True}
            assert res["is_simulated"] is True
        total += body["count"]
        v = s["MANAGER"].get(f"{API}/borrowers/{ids[ref]}/verification", timeout=30)
        assert v.status_code == 200 and v.json()["overall_status"] == min(expected, key=["FAILED", "DUPLICATE", "STALE_DATA", "PENDING_CONFIRMATION", "VERIFIED"].index)
        _no_floats(v.json())
    assert db.audit_logs.count_documents({"event_type": "VERIFY"}) - audit_before == total
    assert db.verification_records.count_documents({}) - vr_before == total
    assert list(db.ledger_entries.find({}, {"_id": 0}).sort("id", 1)) == ledger_before
    assert list(db.loan_accounts.find({}, {"_id": 0}).sort("id", 1)) == loans_before


def test_stale_detail_and_get_by_id(s, ids):
    body = _run(s["MANAGER"], borrower_id=ids["BRW-006"]).json()
    res = body["results"][0]
    fresh = next(c for c in res["checks"] if c["name"] == "freshness")
    assert fresh["passed"] is False and "120 h" in fresh["detail"]
    g = s["MANAGER"].get(f"{API}/verification/{res['verification_id']}", timeout=30)
    assert g.status_code == 200 and g.json()["status"] == "STALE_DATA"
    assert s["MANAGER_B"].get(f"{API}/verification/{res['verification_id']}", timeout=30).status_code == 404
    assert s["AGENT"].get(f"{API}/verification/{res['verification_id']}", timeout=30).status_code == 404


def test_rerun_appends(s, ids):
    db = _db()
    before = db.verification_records.count_documents({})
    _run(s["MANAGER"], borrower_id=ids["BRW-001"])
    assert db.verification_records.count_documents({}) == before + 1
    t = s["MANAGER"].get(f"{API}/transactions", params={"borrower_id": ids["BRW-001"]}, timeout=30).json()
    assert t["items"][0]["verification_runs"] >= 2


def test_org_b(s, ids):
    r = _run(s["MANAGER_B"], borrower_id=ids["BRW-B01"])
    assert r.status_code == 200 and [x["status"] for x in r.json()["results"]] == ["VERIFIED"]
    assert _run(s["MANAGER_B"], borrower_id=ids["BRW-001"]).status_code == 404
    assert s["MANAGER_B"].get(f"{API}/borrowers/{ids['BRW-001']}/verification", timeout=30).status_code == 404
    assert _run(s["MANAGER"], borrower_id=ids["BRW-B01"]).status_code == 404


# --- RBAC
def test_agent_scope(s, ids):
    for ref in ("BRW-001", "BRW-002", "BRW-003"):
        assert _run(s["AGENT"], borrower_id=ids[ref]).status_code == 200
    for ref in ("BRW-004", "BRW-005", "BRW-006", "BRW-B01"):
        assert _run(s["AGENT"], borrower_id=ids[ref]).status_code == 404, ref
        assert s["AGENT"].get(f"{API}/borrowers/{ids[ref]}/verification", timeout=30).status_code == 404
    t4 = s["MANAGER"].get(f"{API}/transactions", params={"borrower_id": ids["BRW-004"]}, timeout=30).json()["items"][0]["id"]
    assert _run(s["AGENT"], txn_ids=[t4]).status_code == 404
    agent_txns = s["AGENT"].get(f"{API}/transactions", timeout=30).json()
    assert {i["loan_ref_reported"] for i in agent_txns["items"]} <= {"LN-1001", "LN-1002", "LN-1003"}


def test_admin_403_unauth_401_body_validation(s, ids):
    assert _run(s["ADMIN"], borrower_id=ids["BRW-001"]).status_code == 403
    assert requests.post(f"{API}/verification/run", json={"borrower_id": ids["BRW-001"]}, timeout=30).status_code == 401
    assert requests.get(f"{API}/transactions", timeout=30).status_code == 401
    assert _run(s["MANAGER"]).status_code == 422
    t = s["MANAGER"].get(f"{API}/transactions", params={"borrower_id": ids["BRW-001"]}, timeout=30).json()["items"][0]["id"]
    assert _run(s["MANAGER"], borrower_id=ids["BRW-001"], txn_ids=[t]).status_code == 422
    assert _run(s["MANAGER"], txn_ids=[]).status_code == 422
    assert _run(s["MANAGER"], borrower_id=ids["BRW-001"], extra=1).status_code == 422


# --- Imports validation
def _imp(sess, name, content, key="AUTO", source="SRC-UPI-A"):
    headers = {} if key is None else {"Idempotency-Key": f"TEST_{uuid.uuid4().hex[:16]}" if key == "AUTO" else key}
    r = sess.post(f"{API}/imports", files={"file": (name, io.BytesIO(content))}, data={"source_code": source}, headers=headers, timeout=60)
    if r.status_code == 202:
        CREATED_JOBS.append(r.json()["job_id"])
    return r


def _wait(sess, job_id):
    import time
    for _ in range(30):
        j = sess.get(f"{API}/imports/{job_id}", timeout=30).json()
        if j["status"] in ("DONE", "FAILED"):
            return j
        time.sleep(1)
    raise AssertionError("import did not finish")


HDR = b"txn_ref,loan_ref,borrower_ref,amount,mode,status,txn_at\n"


def test_import_validation(s):
    m = s["MANAGER"]
    assert _imp(m, "a.csv", HDR + b"1,2,3,4,UPI,SUCCESS,x\n", key=None).status_code == 400
    assert _imp(m, "a.txt", HDR).status_code == 422
    assert _imp(m, "a.csv", b"").status_code == 422
    assert _imp(m, "a.csv", HDR + b"x" * (1_048_577)).status_code == 413
    assert _imp(m, "a.json", b"{bad json").status_code == 422
    assert _imp(m, "a.csv", b"txn_ref,loan_ref,amount\n1,2,3\n").status_code == 422
    assert _imp(m, "a.csv", HDR + b"1,2,3,4,UPI,SUCCESS,x\n", source="SRC-NOPE").status_code == 404
    assert _imp(s["AGENT"], "a.csv", HDR + b"1,2,3,4,UPI,SUCCESS,x\n").status_code == 403
    assert _imp(s["MANAGER_B"], "a.csv", HDR + b"1,2,3,4,UPI,SUCCESS,x\n").status_code == 404  # Org A source invisible
    assert requests.post(f"{API}/imports", files={"file": ("a.csv", io.BytesIO(HDR))}, data={"source_code": "SRC-UPI-A"}, headers={"Idempotency-Key": "TEST_abcdefgh"}, timeout=30).status_code == 401


def test_json_float_and_naive_timestamp_rejected(s):
    ref = str(uuid.uuid4().int)[:12]
    rows = [{"txn_ref": ref, "loan_ref": "LN-1001", "borrower_ref": "BRW-001", "amount": 100.5, "mode": "UPI", "status": "SUCCESS", "txn_at": "2026-12-04T09:30:00+05:30"},
            {"txn_ref": ref + "1", "loan_ref": "LN-1001", "borrower_ref": "BRW-001", "amount": "100.50", "mode": "UPI", "status": "SUCCESS", "txn_at": "2026-12-04T09:30:00"}]
    r = _imp(s["MANAGER"], "a.json", json.dumps(rows).encode())
    assert r.status_code == 202
    j = _wait(s["MANAGER"], r.json()["job_id"])
    _no_floats(j)
    assert j["records_inserted"] == 0 and j["records_rejected"] == 2 and all(x["reason"] for x in j["rejected_report"])


def test_sample_file_counts_idempotency_bad_utr_failed(s):
    m = s["MANAGER"]
    content = open(SAMPLE, "rb").read()
    key = f"TEST_{uuid.uuid4().hex[:16]}"
    r = _imp(m, "sample_upload.csv", content, key=key)
    assert r.status_code == 202 and r.json()["replayed"] is False
    job_id = r.json()["job_id"]
    j = _wait(m, job_id)
    assert (j["records_inserted"], j["records_duplicate"], j["records_rejected"]) == (2, 1, 1), j
    assert j["rejected_report"][0]["txn_ref"] == "856789012345"
    raw = _db().payment_transactions.find_one({"import_job_id": job_id, "txn_ref": "8123"})
    assert raw["raw_payload"]["amount"] == "12000.00" and raw["amount_paise"] == 1_200_000
    # replay same key + same file
    r2 = _imp(m, "sample_upload.csv", content, key=key)
    assert r2.status_code == 202 and r2.json()["job_id"] == job_id and r2.json()["replayed"] is True
    # same key different file
    assert _imp(m, "sample_upload.csv", content + b"\n", key=key).status_code == 409
    # new key same file
    r3 = _imp(m, "sample_upload.csv", content)
    j3 = _wait(m, r3.json()["job_id"])
    assert (j3["records_inserted"], j3["records_duplicate"], j3["records_rejected"]) == (0, 3, 1), j3
    # bad UTR 8123 -> FAILED
    res = _run(m, txn_ids=[raw["id"]]).json()["results"][0]
    assert res["status"] == "FAILED" and "utr_format" in res["failed_checks"]
