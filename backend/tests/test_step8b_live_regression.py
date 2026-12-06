# Step 8 retest (iteration 8): non-ordered live regression for RBAC 403s, tenant isolation 404s, contact gate 409,
# double-decision / double-escalation 409s. Mostly read-only; writes: CONTACT_BLOCKED audit rows, and the concurrent
# reject test REJECTS the BRW-002 REVIEW recommendation if it is still PENDING (skipped otherwise).
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests
from dotenv import dotenv_values

FE_ENV = dotenv_values("/app/frontend/.env")
BE_ENV = dotenv_values("/app/backend/.env")
API = f"{FE_ENV['REACT_APP_BACKEND_URL'].rstrip('/')}/api/v1"
CREDS = {
    "MANAGER": ("manager@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
    "AGENT": ("agent@demo.fieldcollect", BE_ENV["SEED_PASSWORD_AGENT"]),
    "MANAGER_B": ("manager.b@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
}
LONG = "TEST_ iter8 regression reason, long enough"


def _login(key):
    s = requests.Session()
    email, pw = CREDS[key]
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed for {key}: {r.status_code}")
    return s


@pytest.fixture(scope="module")
def s():
    return {k: _login(k) for k in CREDS}


def _recs(sess):
    r = sess.get(f"{API}/recommendations", timeout=30)
    assert r.status_code == 200, r.text
    return {i["borrower_ref"]: i for i in r.json()["items"]}


def _cases(sess):
    r = sess.get(f"{API}/cases", timeout=30)
    assert r.status_code == 200, r.text
    return r.json()["items"]


# --- RBAC: agent cannot decide, create cases, close or assign ---
def test_agent_403s(s):
    a = s["AGENT"]
    mine = _recs(a)
    assert {"BRW-001", "BRW-002", "BRW-003"} <= set(mine)
    rid = mine["BRW-001"]["id"]
    for path, body in [("approve", {}), ("reject", {"reason": LONG}), ("override", {"reason": LONG, "action": "REVIEW"})]:
        r = a.post(f"{API}/recommendations/{rid}/{path}", json=body, timeout=30)
        assert r.status_code == 403, (path, r.text)
        assert r.json()["error"]["code"]
    loan = _recs(s["MANAGER"])["BRW-005"]["loan_id"]
    assert a.post(f"{API}/cases", json={"loan_id": loan}, timeout=30).status_code == 403
    case = next(c for c in _cases(a) if c["borrower_ref"] == "BRW-001")
    assert a.post(f"{API}/cases/{case['id']}/status", json={"status": "CLOSED"}, timeout=30).status_code == 403
    assert a.post(f"{API}/cases/{case['id']}/assign", json={"agent_id": case["agent_id"]}, timeout=30).status_code == 403


# --- sorted /cases is stable across requests ---
def test_cases_order_stable(s):
    orders = [[c["id"] for c in _cases(s["MANAGER"])] for _ in range(4)]
    assert all(o == orders[0] for o in orders), orders


# --- tenant isolation: org B gets 404 on org-A ids ---
def test_org_b_isolation(s):
    b, m = s["MANAGER_B"], s["MANAGER"]
    a_recs = _recs(m)
    assert not set(_recs(b)) & set(a_recs)
    rid = a_recs["BRW-005"]["id"]
    case = _cases(m)[0]
    checks = [
        b.post(f"{API}/recommendations/{rid}/approve", json={}, timeout=30),
        b.post(f"{API}/recommendations/{rid}/override", json={"reason": LONG, "action": "REVIEW"}, timeout=30),
        b.post(f"{API}/recommendations/{rid}/reject", json={"reason": LONG}, timeout=30),
        b.get(f"{API}/cases/{case['id']}", timeout=30),
        b.post(f"{API}/cases/{case['id']}/activities", json={"type": "NOTE", "outcome": "OTHER", "note": LONG}, timeout=30),
        b.post(f"{API}/cases", json={"loan_id": a_recs["BRW-005"]["loan_id"]}, timeout=30),
    ]
    assert [r.status_code for r in checks] == [404] * 6, [(r.status_code, r.text[:80]) for r in checks]
    assert not {c["id"] for c in _cases(b)} & {c["id"] for c in _cases(m)}


# --- contact gate: CALL on the REVIEW case is blocked ---
def test_call_on_review_case_409(s):
    a = s["AGENT"]
    case = next(c for c in _cases(a) if c["borrower_ref"] == "BRW-002")
    r = a.post(f"{API}/cases/{case['id']}/activities", json={"type": "CALL", "outcome": "NO_ANSWER", "note": "TEST_ blocked call"}, timeout=30)
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] == "RECOVERY_NOT_ALLOWED"


# --- unauthenticated ---
def test_unauth_401():
    for path in ("recommendations", "cases"):
        assert requests.get(f"{API}/{path}", timeout=30).status_code == 401


# --- duplicate case for a loan ---
def test_duplicate_case_409(s):
    m = s["MANAGER"]
    loan = _recs(m)["BRW-003"]["loan_id"]
    r = m.post(f"{API}/cases", json={"loan_id": loan}, timeout=30)
    assert r.status_code == 409 and r.json()["error"]["code"] == "CASE_EXISTS", r.text


# --- concurrent decisions: unique index allows exactly one ---
def test_concurrent_reject_only_one_wins(s):
    rec = _recs(s["MANAGER"])["BRW-002"]
    if rec["approval_state"] != "PENDING":
        pytest.skip("BRW-002 already decided")
    sessions = [_login("MANAGER") for _ in range(5)]
    with ThreadPoolExecutor(5) as ex:
        res = list(ex.map(lambda x: x.post(f"{API}/recommendations/{rec['id']}/reject", json={"reason": LONG}, timeout=30), sessions))
    codes = sorted(r.status_code for r in res)
    assert codes.count(200) == 1 and codes.count(409) == 4, codes
    assert all(r.json()["error"]["code"] == "ALREADY_DECIDED" for r in res if r.status_code == 409)
