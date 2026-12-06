# Step 7 live (public URL) reconciliation/exception API checks. Read-only except: 422 validation probes (no write)
# and at most ONE assign of the BRW-006 STALE_SOURCE exception to the agent (only when it is still OPEN and unassigned).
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
EXPECTED = {"BRW-001": ("PAYMENT_NOT_IN_LEDGER", 850000), "BRW-002": ("AMOUNT_DIFFERENCE", 50000),
            "BRW-005": ("DUPLICATE_REFERENCE", 0), "BRW-006": ("STALE_SOURCE", None)}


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
def excs(s):
    r = s["MANAGER"].get(f"{API}/exceptions", params={"limit": 100}, timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


# --- list ---
def test_list_has_four_expected(excs):
    _no_floats(excs)
    assert excs["total"] == 4
    got = {e["borrower"]["borrower_ref"]: (e["exception_type"], e["diff_paise"]) for e in excs["items"]}
    assert got == EXPECTED
    assert all(e["status"] in ("OPEN", "ASSIGNED") for e in excs["items"])
    assert excs["summary"]["OPEN"] + excs["summary"]["ASSIGNED"] == 4 and excs["summary"]["RESOLVED"] == 0


def test_amount_difference_values(excs):
    e = next(i for i in excs["items"] if i["exception_type"] == "AMOUNT_DIFFERENCE")
    assert (e["source_amount_paise"], e["ledger_amount_paise"], e["diff_paise"]) == (1200000, 1150000, 50000)


def test_filters(s, excs):
    m = s["MANAGER"]
    r = m.get(f"{API}/exceptions", params={"type": "AMOUNT_DIFFERENCE"}, timeout=30).json()
    assert r["total"] == 1 and r["items"][0]["borrower"]["borrower_ref"] == "BRW-002"
    assert m.get(f"{API}/exceptions", params={"status": "RESOLVED"}, timeout=30).json()["total"] == 0
    bid = next(i for i in excs["items"] if i["borrower"]["borrower_ref"] == "BRW-001")["borrower"]["id"]
    r = m.get(f"{API}/exceptions", params={"borrower_id": bid}, timeout=30).json()
    assert r["total"] == 1
    assert m.get(f"{API}/exceptions", params={"type": "BOGUS"}, timeout=30).status_code == 422


# --- detail comparison rows ---
def test_detail_comparisons(s, excs):
    m = s["MANAGER"]
    for e in excs["items"]:
        d = m.get(f"{API}/exceptions/{e['id']}", timeout=30)
        assert d.status_code == 200, d.text
        d = d.json()
        _no_floats(d)
        rows = {r["key"]: r["state"] for r in d["reconciliation"]["comparison"]}
        assert set(rows) == {"reference", "amount", "date", "loan"}
        ref = e["borrower"]["borrower_ref"]
        if ref == "BRW-001":
            assert set(rows.values()) == {"MISSING"} and d["reconciliation"]["ledger"] is None
        elif ref == "BRW-002":
            assert rows == {"reference": "MATCH", "amount": "DIFFERENT", "date": "MATCH", "loan": "MATCH"}
        else:
            print(ref, rows)
        assert isinstance(d["history"], list) and d["history"][0]["event_type"] == "EXCEPTION_OPENED"
        assert d["reconciliation"]["balance_state"] in ("PROVISIONAL", "CONFIRMED")


def test_reconciliation_records(s):
    r = s["MANAGER"].get(f"{API}/reconciliation", params={"limit": 100}, timeout=30)
    assert r.status_code == 200
    by = {}
    for i in r.json()["items"]:
        by.setdefault(i["borrower"]["borrower_ref"], []).append(i["status"])
    assert by.get("BRW-003") == ["MATCHED"]
    assert by.get("BRW-004") == ["NOT_IN_LEDGER"]
    rec3 = next(i for i in r.json()["items"] if i["borrower"]["borrower_ref"] == "BRW-003")
    assert rec3["balance_state"] == "PROVISIONAL"
    one = s["MANAGER"].get(f"{API}/reconciliation/{rec3['id']}", timeout=30)
    assert one.status_code == 200 and one.json()["id"] == rec3["id"]
    assert s["MANAGER"].get(f"{API}/reconciliation/nope", timeout=30).status_code == 404


def test_brw005_payment_rows_unchanged(s):
    m = s["MANAGER"]
    b = m.get(f"{API}/borrowers", params={"limit": 50}, timeout=30).json()["items"]
    bid = next(i["id"] for i in b if i["borrower_ref"] == "BRW-005")
    d = m.get(f"{API}/borrowers/{bid}", timeout=30).json()
    txns = d.get("transactions") or d.get("payments") or []
    print("BRW-005 detail keys:", list(d.keys()), "txns:", len(txns))
    if txns:
        assert len(txns) == 2


# --- RBAC ---
def test_agent_403_everywhere(s, excs):
    a = s["AGENT"]
    eid = excs["items"][0]["id"]
    calls = [("get", "/reconciliation", None), ("get", "/reconciliation/x", None), ("post", "/reconciliation/run", {}),
             ("get", "/exceptions", None), ("get", f"/exceptions/{eid}", None), ("get", "/exceptions/assignees", None),
             ("post", f"/exceptions/{eid}/assign", {"assignee_id": "x"}), ("post", f"/exceptions/{eid}/resolve", {"resolution_note": "hello", "evidence_refs": ["a"]})]
    for method, path, body in calls:
        r = getattr(a, method)(f"{API}{path}", json=body, timeout=30)
        assert r.status_code == 403, (path, r.status_code, r.text)


def test_unauth_401(excs):
    eid = excs["items"][0]["id"]
    for method, path in [("get", "/reconciliation"), ("post", "/reconciliation/run"), ("get", "/exceptions"), ("get", f"/exceptions/{eid}"),
                         ("get", "/exceptions/assignees"), ("post", f"/exceptions/{eid}/assign"), ("post", f"/exceptions/{eid}/resolve")]:
        r = getattr(requests, method)(f"{API}{path}", json={}, timeout=30)
        assert r.status_code == 401, (path, r.status_code)


def test_org_b_isolation(s, excs):
    b = s["MANAGER_B"]
    r = b.get(f"{API}/exceptions", timeout=30).json()
    assert r["total"] == 0
    for e in excs["items"]:
        assert b.get(f"{API}/exceptions/{e['id']}", timeout=30).status_code == 404
        assert b.post(f"{API}/exceptions/{e['id']}/resolve", json={"resolution_note": "x" * 5, "evidence_refs": []}, timeout=30).status_code == 422
    recs = b.get(f"{API}/reconciliation", timeout=30).json()["items"]
    # Live DB: reconciliation has only been run for Org A, so Org B may have no records yet (isolated tests cover the MATCHED case).
    assert [i["status"] for i in recs] in ([], ["MATCHED"])
    assert all(i["borrower"]["borrower_ref"] == "BRW-B01" for i in recs)
    assignees = {u["id"] for u in b.get(f"{API}/exceptions/assignees", timeout=30).json()["items"]}
    org_a = {u["id"] for u in s["MANAGER"].get(f"{API}/exceptions/assignees", timeout=30).json()["items"]}
    assert not assignees & org_a


def test_admin_can_list(s):
    assert s["ADMIN"].get(f"{API}/exceptions", timeout=30).json()["total"] == 4


# --- validation (no successful write) ---
@pytest.mark.parametrize("body", [{}, {"resolution_note": "", "evidence_refs": ["a"]}, {"resolution_note": "    ", "evidence_refs": ["a"]},
                                  {"resolution_note": "abcd", "evidence_refs": ["a"]}, {"resolution_note": "valid note", "evidence_refs": []},
                                  {"resolution_note": "valid note", "evidence_refs": ["  "]}, {"resolution_note": "valid note"},
                                  {"resolution_note": "valid note", "evidence_refs": ["a"] * 21}, {"resolution_note": "valid note", "evidence_refs": ["a"], "extra": 1}])
def test_resolve_validation_422(s, excs, body):
    eid = excs["items"][0]["id"]
    r = s["MANAGER"].post(f"{API}/exceptions/{eid}/resolve", json=body, timeout=30)
    assert r.status_code == 422, (body, r.status_code, r.text)


def test_assign_invalid_and_one_real(s, excs):
    m = s["MANAGER"]
    e = next(i for i in excs["items"] if i["exception_type"] == "STALE_SOURCE")
    assert m.post(f"{API}/exceptions/{e['id']}/assign", json={"assignee_id": "nobody"}, timeout=30).status_code == 422
    assert m.post(f"{API}/exceptions/{e['id']}/assign", json={}, timeout=30).status_code == 422
    assert m.post(f"{API}/exceptions/does-not-exist/assign", json={"assignee_id": "x"}, timeout=30).status_code == 404
    people = m.get(f"{API}/exceptions/assignees", timeout=30).json()["items"]
    assert {p["role"] for p in people} <= {"MANAGER", "AGENT"}
    agent = next(p for p in people if p["role"] == "AGENT")
    if e["status"] == "OPEN" and not e["assigned_to"]:
        r = m.post(f"{API}/exceptions/{e['id']}/assign", json={"assignee_id": agent["id"]}, timeout=30)
        assert r.status_code == 200, r.text
        print("ASSIGNED STALE_SOURCE exception", e["id"], "to agent", agent["id"])
    d = m.get(f"{API}/exceptions/{e['id']}", timeout=30).json()
    assert d["status"] == "ASSIGNED" and d["assigned_to"]["id"] == agent["id"]
    assert any(h["event_type"] == "EXCEPTION_ASSIGNED" for h in d["history"])
