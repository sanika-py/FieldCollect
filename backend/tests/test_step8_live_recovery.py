# Step 8 live (public URL) recommendations + recovery workflow API tests.
# LIVE WRITES (documented in the report): approve BRW-001 HOLD; override BRW-005 INVESTIGATE->REVIEW; agent NOTE + CALL on BRW-003 case;
# PROMISE_TO_PAY on BRW-003 case (flips BRW-003 to WAIT); escalate BRW-002 case. Tests are ordered and must run in one process (-p no:xdist).
from datetime import datetime, timezone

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
    "MANAGER_B": ("manager.b@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
}
LONG = "TEST_ step8 reviewer reason, long enough"


def _login(key):
    s = requests.Session()
    email, pw = CREDS[key]
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def s():
    return {k: _login(k) for k in CREDS}


def _recs(sess):
    r = sess.get(f"{API}/recommendations", timeout=30)
    assert r.status_code == 200, r.text
    return r.json()


def _by_ref(sess):
    return {i["borrower_ref"]: i for i in _recs(sess)["items"]}


def _cases(sess):
    r = sess.get(f"{API}/cases", timeout=30)
    assert r.status_code == 200, r.text
    return {c["borrower_ref"]: c for c in r.json()["items"]}


# --- recommendations list (manager) ---
def test_manager_list_six(s):
    data = _recs(s["MANAGER"])
    got = {i["borrower_ref"]: i["action"] for i in data["items"]}
    print(got)
    assert got == {"BRW-001": "HOLD", "BRW-002": "REVIEW", "BRW-003": "PROCEED", "BRW-004": "WAIT", "BRW-005": "INVESTIGATE", "BRW-006": "REFRESH_DATA"}
    assert data["items"][0]["action"] == "PROCEED"
    for i in data["items"]:
        assert i["reason_codes"] and i["evidence_refs"] and i["change_conditions"], i["borrower_ref"]
        assert i["rule_version"] == "rec-v1" and i["data_fresh_as_of"] and i["approval_state"]
        assert (i["priority_score"] is not None) == (i["action"] == "PROCEED"), i["borrower_ref"]
    assert isinstance(data["items"][0]["priority_score"], int)


# --- RBAC (agent) ---
def test_agent_rbac(s):
    a, m = s["AGENT"], s["MANAGER"]
    mine = _by_ref(a)
    assert set(mine) == {"BRW-001", "BRW-002", "BRW-003"}
    rid = mine["BRW-001"]["id"]
    for path, body in [("approve", {}), ("reject", {"reason": LONG}), ("override", {"reason": LONG, "action": "REVIEW"})]:
        r = a.post(f"{API}/recommendations/{rid}/{path}", json=body, timeout=30)
        assert r.status_code == 403, (path, r.status_code, r.text)
    loan = _by_ref(m)["BRW-004"]["loan_id"]
    assert a.post(f"{API}/cases", json={"loan_id": loan}, timeout=30).status_code == 403
    assert set(_cases(a)) == {"BRW-001", "BRW-002", "BRW-003"}


# --- decisions (manager) ---
def test_approve_not_required_409(s):
    r = s["MANAGER"].post(f"{API}/recommendations/{_by_ref(s['MANAGER'])['BRW-003']['id']}/approve", json={}, timeout=30)
    assert r.status_code == 409 and r.json()["error"]["code"] == "APPROVAL_NOT_REQUIRED", r.text


def test_override_hold_409(s):
    r = s["MANAGER"].post(f"{API}/recommendations/{_by_ref(s['MANAGER'])['BRW-001']['id']}/override", json={"reason": LONG, "action": "REVIEW"}, timeout=30)
    assert r.status_code == 409 and r.json()["error"]["code"] == "NOT_OVERRIDABLE", r.text


def test_approve_hold_releases(s):
    m = s["MANAGER"]
    rec = _by_ref(m)["BRW-001"]
    if rec["approval_state"] == "PENDING":
        r = m.post(f"{API}/recommendations/{rec['id']}/approve", json={"note": "TEST_ release hold"}, timeout=30)
        assert r.status_code == 200, r.text
        assert r.json()["decision"] == "APPROVED"
        print("APPROVED BRW-001 rec", rec["id"])
    after = _by_ref(m)["BRW-001"]
    assert after["approval_state"] == "APPROVED" and after["contact_allowed"] is True
    assert m.post(f"{API}/recommendations/{rec['id']}/approve", json={}, timeout=30).status_code == 409  # ALREADY_DECIDED


def test_override_validation(s):
    m = s["MANAGER"]
    rid = _by_ref(m)["BRW-005"]["id"]
    r = m.post(f"{API}/recommendations/{rid}/override", json={"reason": LONG, "action": "PROCEED"}, timeout=30)
    assert r.status_code == 422, r.text
    r = m.post(f"{API}/recommendations/{rid}/override", json={"reason": "too short", "action": "REVIEW"}, timeout=30)
    assert r.status_code == 422, r.text
    r = m.post(f"{API}/recommendations/{rid}/override", json={"reason": "   padded   ", "action": "REVIEW"}, timeout=30)
    assert r.status_code == 422, r.text
    r = m.post(f"{API}/recommendations/{rid}/override", json={"reason": LONG, "action": "INVESTIGATE"}, timeout=30)
    assert r.status_code == 422, r.text  # same action
    r = m.post(f"{API}/recommendations/{rid}/reject", json={"reason": "short"}, timeout=30)
    assert r.status_code == 422, r.text


def test_override_review_audited(s):
    m = s["MANAGER"]
    rec = _by_ref(m)["BRW-005"]
    if rec["approval_state"] == "PENDING":
        r = m.post(f"{API}/recommendations/{rec['id']}/override", json={"reason": LONG, "action": "REVIEW"}, timeout=30)
        assert r.status_code == 200, r.text
        print("OVERRIDDEN BRW-005 rec", rec["id"])
    after = _by_ref(m)["BRW-005"]
    assert after["approval_state"] == "OVERRIDDEN" and after["effective_action"] == "REVIEW" and after["action"] == "INVESTIGATE"
    assert after["decision"]["reason"] == LONG and after["contact_allowed"] is False
    db = MongoClient(BE_ENV["MONGO_URL"])[BE_ENV["DB_NAME"]]
    log = db.audit_logs.find_one({"event_type": "RECOMMENDATION_OVERRIDDEN", "entity_id": rec["id"]}, {"_id": 0})
    assert log is not None
    print("audit:", {k: log.get(k) for k in ("stage", "event_type", "before", "after")})


# --- cases & activities (agent) ---
def test_agent_note_and_call_brw003(s):
    a = s["AGENT"]
    cid = _cases(a)["BRW-003"]["id"]
    r = a.post(f"{API}/cases/{cid}/activities", json={"type": "NOTE", "note": "TEST_ step8 api note"}, timeout=30)
    assert r.status_code == 201, r.text
    note_id = r.json()["id"]
    r = a.post(f"{API}/cases/{cid}/activities", json={"type": "CALL", "outcome": "TEST_ spoke", "note": "TEST_ step8 api call"}, timeout=30)
    assert r.status_code == 201, r.text
    call_id = r.json()["id"]
    fresh = _login("AGENT")
    acts = {x["id"]: x for x in fresh.get(f"{API}/cases/{cid}", timeout=30).json()["activities"]}
    assert note_id in acts and call_id in acts and acts[call_id]["type"] == "CALL"
    print("BRW-003 activities created:", note_id, call_id)


def test_call_review_409(s):
    a = s["AGENT"]
    cid = _cases(a)["BRW-002"]["id"]
    r = a.post(f"{API}/cases/{cid}/activities", json={"type": "CALL", "note": "TEST_ blocked"}, timeout=30)
    assert r.status_code == 409 and r.json()["error"]["code"] == "RECOVERY_NOT_ALLOWED", r.text


def test_promise_validation_422(s):
    a = s["AGENT"]
    cid = _cases(a)["BRW-003"]["id"]
    for body in [{"type": "PROMISE_TO_PAY", "promised_amount": "5000.00", "promised_date": "2026-12-01"},
                 {"type": "PROMISE_TO_PAY", "promised_amount": "abc", "promised_date": "2026-12-20"},
                 {"type": "PROMISE_TO_PAY", "promised_amount": "0", "promised_date": "2026-12-20"},
                 {"type": "PROMISE_TO_PAY", "promised_amount": "5000.00", "promised_date": "20-12-2026"},
                 {"type": "PROMISE_TO_PAY", "promised_amount": "5000.123", "promised_date": "2026-12-20"},
                 {"type": "ESCALATION_REQUEST", "note": "x"}]:
        r = a.post(f"{API}/cases/{cid}/activities", json=body, timeout=30)
        assert r.status_code == 422, (body, r.status_code, r.text)


def test_promise_flips_to_wait(s):
    a = s["AGENT"]
    cid = _cases(a)["BRW-003"]["id"]
    r = a.post(f"{API}/cases/{cid}/activities", json={"type": "PROMISE_TO_PAY", "promised_amount": "5000.00", "promised_date": "2026-12-20", "note": "TEST_ promise"}, timeout=30)
    assert r.status_code == 201, r.text
    assert r.json()["promised_amount_paise"] == 500000 and r.json()["promised_date"] == "2026-12-20"
    print("BRW-003 promise:", r.json()["id"])
    rec = _by_ref(s["MANAGER"])["BRW-003"]
    assert rec["action"] == "WAIT" and rec["reason_codes"] == ["PROMISE_PENDING"] and rec["priority_score"] is None
    assert rec["contact_allowed"] is False
    r = a.post(f"{API}/cases/{cid}/activities", json={"type": "CALL", "note": "TEST_ blocked after promise"}, timeout=30)
    assert r.status_code == 409, r.text


def test_escalate(s):
    a = s["AGENT"]
    cid = _cases(a)["BRW-002"]["id"]
    assert a.post(f"{API}/cases/{cid}/escalate", json={"reason": "short"}, timeout=30).status_code == 422
    r = a.post(f"{API}/cases/{cid}/escalate", json={"reason": "TEST_ borrower disputes the amount"}, timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "ESCALATED"
    assert any(x["type"] == "ESCALATION_REQUEST" for x in r.json()["activities"])


def test_agent_manager_only_case_actions_403(s):
    a = s["AGENT"]
    cid = _cases(a)["BRW-002"]["id"]
    assert a.post(f"{API}/cases/{cid}/status", json={"status": "CLOSED"}, timeout=30).status_code == 403
    assert a.post(f"{API}/cases/{cid}/assign", json={"agent_id": "x"}, timeout=30).status_code == 403


# --- tenant isolation ---
def test_org_b_isolation(s):
    b, m = s["MANAGER_B"], s["MANAGER"]
    refs = {i["borrower_ref"] for i in _recs(b)["items"]}
    assert refs <= {"BRW-B01"}
    assert set(_cases(b)) <= {"BRW-B01"}
    a_recs = _by_ref(m)
    for ref in ("BRW-002", "BRW-006"):
        rid = a_recs[ref]["id"]
        assert b.post(f"{API}/recommendations/{rid}/approve", json={}, timeout=30).status_code == 404
        assert b.post(f"{API}/recommendations/{rid}/override", json={"reason": LONG, "action": "WAIT"}, timeout=30).status_code == 404
        assert b.post(f"{API}/recommendations/{rid}/reject", json={"reason": LONG}, timeout=30).status_code == 404
    for c in _cases(m).values():
        assert b.get(f"{API}/cases/{c['id']}", timeout=30).status_code == 404
        assert b.post(f"{API}/cases/{c['id']}/activities", json={"type": "NOTE", "note": "x"}, timeout=30).status_code == 404
    assert b.post(f"{API}/cases", json={"loan_id": a_recs["BRW-004"]["loan_id"]}, timeout=30).status_code == 404


def test_unauth_401():
    for method, path in [("get", "/recommendations"), ("post", "/recommendations/run"), ("get", "/cases"), ("post", "/cases")]:
        assert getattr(requests, method)(f"{API}{path}", json={}, timeout=30).status_code == 401, path
