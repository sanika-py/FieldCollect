# Read-only live checks: borrower-level overall verification status (GET only, no mutation)
import os
import pytest
import requests
from dotenv import dotenv_values

FE = dotenv_values("/app/frontend/.env")
BE = dotenv_values("/app/backend/.env")
BASE_URL = FE["REACT_APP_BACKEND_URL"].rstrip("/") + "/api/v1"
PRECEDENCE = ["FAILED", "DUPLICATE", "MISMATCH", "STALE_DATA", "UNVERIFIED", "PENDING_CONFIRMATION", "MANUAL_REVIEW", "VERIFIED"]
EXPECTED = {"BRW-001": "VERIFIED", "BRW-004": "PENDING_CONFIRMATION", "BRW-005": "DUPLICATE", "BRW-006": "STALE_DATA"}


@pytest.fixture(scope="module")
def mgr():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/auth/login", json={"email": "manager@demo.fieldcollect", "password": BE["SEED_PASSWORD_MANAGER"]})
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    return s


@pytest.fixture(scope="module")
def borrowers(mgr):
    r = mgr.get(f"{BASE_URL}/borrowers", params={"limit": 100})
    assert r.status_code == 200
    return r.json()["items"]


def test_six_org_a_borrowers(borrowers):
    refs = sorted(b["borrower_ref"] for b in borrowers)
    print(refs)
    assert len(borrowers) == 6


def test_overall_consistent_for_all(mgr, borrowers):
    for b in borrowers:
        v = mgr.get(f"{BASE_URL}/borrowers/{b['id']}/verification")
        assert v.status_code == 200, b["borrower_ref"]
        d = v.json()
        txns = d["transactions"]
        statuses = [t["verification"]["status"] if t["verification"] else "UNVERIFIED" for t in txns]
        never = sum(1 for t in txns if not t["verification"])
        exp = min(statuses, key=PRECEDENCE.index) if statuses else "UNVERIFIED"
        print(b["borrower_ref"], statuses, d["overall"])
        assert d["overall_status"] == exp == d["overall"]["status"], b["borrower_ref"]
        assert d["overall"]["total"] == len(txns)
        assert d["overall"]["never_run"] == never
        assert d["overall"]["with_result"] == len(txns) - never
        assert b["verification_status"] == d["overall_status"], b["borrower_ref"]
        b360 = mgr.get(f"{BASE_URL}/borrowers/{b['id']}")
        assert b360.status_code == 200
        assert b360.json()["overall_verification"] == d["overall"], b["borrower_ref"]
        if b["borrower_ref"] in EXPECTED:
            assert d["overall_status"] == EXPECTED[b["borrower_ref"]]


def test_brw005_two_duplicates(mgr, borrowers):
    b = next(x for x in borrowers if x["borrower_ref"] == "BRW-005")
    d = mgr.get(f"{BASE_URL}/borrowers/{b['id']}/verification").json()
    assert [t["verification"]["status"] for t in d["transactions"]].count("DUPLICATE") == 2
    assert d["overall"]["with_result"] == 2 and d["overall"]["total"] == 2


def test_list_filter_by_verification(mgr):
    r = mgr.get(f"{BASE_URL}/borrowers", params={"limit": 100, "verification": "DUPLICATE"})
    assert r.status_code == 200
    items = r.json()["items"]
    assert items and all(i["verification_status"] == "DUPLICATE" for i in items)
