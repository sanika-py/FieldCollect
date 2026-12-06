# Step 5 live (public URL) borrower list + Borrower 360 regression tests. Read-only: never mutates app data.
import pytest
import requests
from dotenv import dotenv_values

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
REFS = [f"BRW-00{i}" for i in range(1, 7)]


def _login(key):
    s = requests.Session()
    email, pw = CREDS[key]
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def s():
    return {k: _login(k) for k in CREDS}


def lst(sess, **params):
    r = sess.get(f"{API}/borrowers", params=params, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


def refs(sess, **params):
    return [i["borrower_ref"] for i in lst(sess, **params)["items"]]


@pytest.fixture(scope="module")
def ids(s):
    return {i["borrower_ref"]: i["id"] for i in lst(s["MANAGER"])["items"]}


# --- List: pagination / search / filters
def test_pagination_5_per_page(s):
    p1, p2 = lst(s["MANAGER"], limit=5, skip=0), lst(s["MANAGER"], limit=5, skip=5)
    assert [i["borrower_ref"] for i in p1["items"]] == REFS[:5] and p1["total"] == 6
    assert [i["borrower_ref"] for i in p2["items"]] == ["BRW-006"]


def test_search(s):
    assert refs(s["MANAGER"], q="Asha") == ["BRW-001"]
    assert refs(s["MANAGER"], q="LN-1003") == ["BRW-003"]
    assert refs(s["MANAGER"], q="brw-006") == ["BRW-006"]


def test_filters(s):
    m = s["MANAGER"]
    assert refs(m, dpd_bucket="31-60") == ["BRW-003"]
    assert refs(m, status="CLOSED") == []
    assert refs(m, agent="unassigned") == ["BRW-004", "BRW-005", "BRW-006"]
    agents = lst(m)["agents"]
    assert len(agents) >= 1
    assert refs(m, agent=agents[0]["id"]) == REFS[:3]
    assert m.get(f"{API}/borrowers", params={"status": "BOGUS"}, timeout=30).status_code == 422


def test_phone_masked_and_paise_ints(s):
    for i in lst(s["MANAGER"])["items"]:
        assert i["phone_masked"].startswith("XXXXXX") and len(i["phone_masked"]) == 10
        assert isinstance(i["outstanding_paise"], int)
        if i["last_payment"]:
            assert isinstance(i["last_payment"]["amount_paise"], int)


# --- Scoping
def test_agent_scope(s, ids):
    a = s["AGENT"]
    body = lst(a)
    assert [i["borrower_ref"] for i in body["items"]] == REFS[:3] and body["agents"] == []
    assert refs(a, agent="unassigned") == []
    for ref in ("BRW-004", "BRW-005", "BRW-006"):
        assert a.get(f"{API}/borrowers/{ids[ref]}", timeout=30).status_code in (403, 404)
    assert a.get(f"{API}/borrowers/{ids['BRW-001']}", timeout=30).status_code == 200


def test_cross_tenant(s, ids):
    b_items = lst(s["MANAGER_B"])["items"]
    assert [i["borrower_ref"] for i in b_items] == ["BRW-B01"]
    b01 = b_items[0]["id"]
    for k in ("MANAGER", "AGENT", "ADMIN"):
        assert s[k].get(f"{API}/borrowers/{b01}", timeout=30).status_code in (403, 404)
    assert s["MANAGER_B"].get(f"{API}/borrowers/{ids['BRW-001']}", timeout=30).status_code in (403, 404)
    assert s["MANAGER_B"].get(f"{API}/borrowers/{b01}", timeout=30).status_code == 200


def test_unauthenticated_401(ids):
    assert requests.get(f"{API}/borrowers", timeout=30).status_code == 401
    assert requests.get(f"{API}/borrowers/{ids['BRW-001']}", timeout=30).status_code == 401


def test_unknown_borrower_404(s):
    assert s["MANAGER"].get(f"{API}/borrowers/does-not-exist", timeout=30).status_code == 404


# --- 360 payload
def _no_floats(obj, path=""):
    if isinstance(obj, float):
        raise AssertionError(f"float at {path}: {obj}")
    if isinstance(obj, dict):
        for k, v in obj.items():
            _no_floats(v, f"{path}.{k}")
    if isinstance(obj, list):
        for n, v in enumerate(obj):
            _no_floats(v, f"{path}[{n}]")


@pytest.mark.parametrize("ref", REFS)
def test_360_payload(s, ids, ref):
    r = s["MANAGER"].get(f"{API}/borrowers/{ids[ref]}", timeout=30)
    assert r.status_code == 200
    p = r.json()
    assert {"profile", "loans", "payments", "latest_verification", "reconciliation", "activities", "recommendation", "sync"} <= set(p)
    assert p["profile"]["pan_masked"].startswith("XXXXXX") and "X" in p["profile"]["aadhaar_masked"]
    assert p["profile"]["phone_masked"].startswith("XXXXXX")
    loan = p["loans"][0]
    assert len(loan["schedule"]) == 12
    assert "source_reported_balance_paise" in loan and "lender_confirmed_balance_paise" in loan
    assert "\"_id\"" not in r.text and "organization_id" not in r.text and "password" not in r.text.lower()
    _no_floats({k: v for k, v in p.items() if k != "sync"})
    if ref == "BRW-001":
        assert loan["provisional"] is True
    if ref == "BRW-006":
        assert any(src["code"] == "SRC-BANK-STALE" for src in p["sync"]["sources"])
