# Step 3 live verification: public API (health, 401 error format) + READ-ONLY inspection of the app DB (counts, types, scenarios, indexes).
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.core.config import APP_VERSION
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

pytestmark = pytest.mark.usefixtures("live_db_lock")

FRONT_ENV = dotenv_values(Path(__file__).resolve().parents[2] / "frontend" / ".env")
BACK_ENV = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or FRONT_ENV["REACT_APP_BACKEND_URL"]).rstrip("/")
DEMO_NOW = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)

BUSINESS = ["users", "borrowers", "loan_accounts", "emi_schedule", "transaction_sources", "import_jobs", "payment_transactions", "ledger_entries",
            "verification_records", "reconciliation_records", "exceptions", "recovery_cases", "recovery_recommendations", "recovery_activities", "audit_logs"]


@pytest.fixture(scope="module")
def db():
    client = MongoClient(BACK_ENV["MONGO_URL"], tz_aware=True)
    yield client[BACK_ENV["DB_NAME"]]
    client.close()


# ---- Public API ----
def test_health():
    r = requests.get(f"{BASE_URL}/api/health", timeout=20)
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "db": "connected", "version": APP_VERSION}


def test_seed_reset_unauthenticated_is_401_and_changes_nothing(db):
    before = {c: db[c].count_documents({}) for c in BUSINESS}
    ts_before = db.borrowers.find_one({"borrower_ref": "BRW-001"}, {"_id": 0, "updated_at": 1, "id": 1})
    r = requests.post(f"{BASE_URL}/api/v1/admin/seed/reset", timeout=20)
    assert r.status_code == 401
    body = r.json()
    assert body["error"]["code"] == "NOT_AUTHENTICATED" and isinstance(body["error"]["message"], str) and body["error"]["message"]
    assert {c: db[c].count_documents({}) for c in BUSINESS} == before
    assert db.borrowers.find_one({"borrower_ref": "BRW-001"}, {"_id": 0, "updated_at": 1, "id": 1}) == ts_before


def test_seed_reset_with_fake_bearer_still_401():
    r = requests.post(f"{BASE_URL}/api/v1/admin/seed/reset", headers={"Authorization": "Bearer fake"}, json={"organization_id": "x"}, timeout=20)
    assert r.status_code == 401 and r.json()["error"]["code"] == "NOT_AUTHENTICATED"


def test_unknown_route_error_format():
    r = requests.get(f"{BASE_URL}/api/v1/does-not-exist", timeout=20)
    assert r.status_code == 404
    assert set(r.json().keys()) == {"error"} and r.json()["error"]["code"] == "HTTP_404" and "message" in r.json()["error"]


def test_wrong_method_error_format():
    r = requests.get(f"{BASE_URL}/api/v1/admin/seed/reset", timeout=20)
    assert r.status_code == 405 and r.json()["error"]["code"] == "HTTP_405"


# ---- DB read-only ----
EXPECTED = {"organizations": 2, "roles": 3, "users": 4, "borrowers": 7, "loan_accounts": 7, "emi_schedule": 84, "transaction_sources": 5,
            "import_jobs": 2, "payment_transactions": 8, "ledger_entries": 5, "recovery_cases": 3,
            "reconciliation_records": 0, "exceptions": 0, "recovery_recommendations": 0, "recovery_activities": 0}


def test_counts(db):
    names = set(db.list_collection_names())
    for c in list(EXPECTED) + ["audit_logs"]:
        assert c in names, f"missing collection {c}"
    actual = {c: db[c].count_documents({}) for c in EXPECTED}  # verification_records grow with every verification run (Step 6), so they are not pinned
    assert "verification_records" in names
    assert actual == EXPECTED
    orgs = {o["code"]: o["id"] for o in db.organizations.find()}
    assert db.borrowers.count_documents({"organization_id": orgs["DEMO-A"]}) == 6
    assert db.borrowers.count_documents({"organization_id": orgs["DEMO-B"]}) == 1


def _walk(value, path, out):
    if isinstance(value, float):
        out.append(path)
    elif isinstance(value, dict):
        for k, v in value.items():
            if k.endswith("_paise") and v is not None and (isinstance(v, bool) or not isinstance(v, int)):
                out.append(f"{path}.{k} not int")
            _walk(v, f"{path}.{k}", out)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _walk(v, f"{path}[{i}]", out)


def test_no_floats_paise_int_and_org_id_everywhere(db):
    bad, missing_org = [], []
    for c in db.list_collection_names():
        for doc in db[c].find({}, {"_id": 0}):
            _walk(doc, c, bad)
            if c in BUSINESS and not doc.get("organization_id"):
                missing_org.append(f"{c}:{doc.get('id')}")
    assert not bad, bad[:10]
    assert not missing_org, missing_org[:10]


def test_sources_simulated(db):
    assert db.transaction_sources.count_documents({"is_simulated": True}) == 5


def _loan(db, ref):
    return db.loan_accounts.find_one({"loan_ref": ref})


def test_scenarios(db):
    # BRW-001
    t = db.payment_transactions.find_one({"txn_ref": "412345678901"})
    assert t["amount_paise"] == 850000 and t["source_status"] == "SUCCESS" and t["mode"] == "UPI"
    assert t["txn_at"].date().isoformat() == "2026-12-02" and t["loan_ref_reported"] == "LN-1001"
    assert db.ledger_entries.count_documents({"utr": "412345678901"}) == 0
    assert _loan(db, "LN-1001")["dpd"] == 12
    # BRW-002
    t2 = db.payment_transactions.find_one({"txn_ref": "523456789012"})
    led = db.ledger_entries.find_one({"utr": "523456789012"})
    assert t2["amount_paise"] == 1200000 and led["amount_paise"] == 1150000 and t2["amount_paise"] - led["amount_paise"] == 50000
    # BRW-003
    l3 = _loan(db, "LN-1003")
    assert l3["dpd"] == 45 and l3["dpd_bucket"] == "31-60"
    # BRW-004
    t4 = db.payment_transactions.find_one({"loan_ref_reported": "LN-1004"})
    assert t4["mode"] == "NACH" and t4["source_status"] == "PENDING"
    # BRW-005
    dups = list(db.payment_transactions.find({"txn_ref": "634567890123"}))
    assert len(dups) == 2 and len({d["source_id"] for d in dups}) == 2
    # BRW-006
    stale = db.transaction_sources.find_one({"code": "SRC-BANK-STALE"})
    assert stale["last_sync_at"] == DEMO_NOW - timedelta(days=5)
    t6 = db.payment_transactions.find_one({"loan_ref_reported": "LN-1006"})
    assert t6["source_id"] == stale["id"]
    # Org B isolation sanity
    b = db.borrowers.find_one({"borrower_ref": "BRW-B01"})
    lb = _loan(db, "LN-B101")
    assert b["organization_id"] == lb["organization_id"] != _loan(db, "LN-1001")["organization_id"]


def _idx(db, c):
    return {i["name"]: i for i in db[c].list_indexes()}


def test_indexes_start_with_org(db):
    problems = []
    for c in BUSINESS:
        for name, ix in _idx(db, c).items():
            if name == "_id_" or (c == "users" and name == "email_unique"):
                continue
            if list(ix["key"].keys())[0] != "organization_id":
                problems.append(f"{c}.{name}")
    assert not problems, problems


@pytest.mark.parametrize("coll,keys", [
    ("borrowers", ["organization_id", "borrower_ref"]),
    ("loan_accounts", ["organization_id", "loan_ref"]),
    ("emi_schedule", ["organization_id", "loan_id", "instalment_no"]),
    ("payment_transactions", ["organization_id", "source_id", "txn_ref"]),
    ("import_jobs", ["organization_id", "idempotency_key"]),
    ("transaction_sources", ["organization_id", "code"]),
])
def test_unique_indexes(db, coll, keys):
    assert any(ix.get("unique") and list(ix["key"].keys()) == keys for ix in _idx(db, coll).values())


def test_exceptions_partial_unique(db):
    ix = _idx(db, "exceptions")["org_one_open_per_loan_txn_type"]
    assert ix["unique"] and list(ix["key"].keys()) == ["organization_id", "loan_id", "txn_id", "exception_type"]
    assert ix["partialFilterExpression"] == {"status": {"$in": ["OPEN", "ASSIGNED"]}}


def test_users_email_unique_global(db):
    ix = _idx(db, "users")["email_unique"]
    assert ix["unique"] and list(ix["key"].keys()) == ["email"]
