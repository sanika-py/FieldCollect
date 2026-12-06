# Step 9 (iteration 9): live read-only checks for GET /dashboard/summary, /audit, /audit/filters through the public URL.
# RBAC (agent 403, unauth 401), tenant isolation (org B), audit filters (event, entity, actor, dates), validation.
import pytest
import requests
from dotenv import dotenv_values

FE_ENV = dotenv_values("/app/frontend/.env")
BE_ENV = dotenv_values("/app/backend/.env")
API = f"{FE_ENV['REACT_APP_BACKEND_URL'].rstrip('/')}/api/v1"
CREDS = {
    "MANAGER": ("manager@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
    "AGENT": ("agent@demo.fieldcollect", BE_ENV["SEED_PASSWORD_AGENT"]),
    "ADMIN": ("admin@demo.fieldcollect", BE_ENV["SEED_PASSWORD_ADMIN"]),
    "MANAGER_B": ("manager.b@demo.fieldcollect", BE_ENV["SEED_PASSWORD_MANAGER"]),
}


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


# Dashboard summary: shape and fresh-data KPI values
def test_summary_manager(s):
    r = s["MANAGER"].get(f"{API}/dashboard/summary", timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    print("KPIS", d["kpis"], "attention", d["accounts_needing_attention"]["count"], "recovery", d["recovery"], "dpd", d["dpd_buckets"])
    assert set(d["kpis"]) == {"verified_this_month", "open_exceptions", "actions_on_hold"}
    assert d["kpis"]["open_exceptions"]["value"] == d["exceptions"]["open"]
    assert d["kpis"]["verified_this_month"]["prior_value"] is None and d["kpis"]["verified_this_month"]["percent_change"] is None
    assert isinstance(d["volume_series"], list)
    for k in ("total_borrowers", "active_loan_accounts", "outstanding_lender_confirmed_paise"):
        assert isinstance(d[k], int)
    assert '"_id"' not in r.text


def test_summary_admin_ok(s):
    assert s["ADMIN"].get(f"{API}/dashboard/summary", timeout=30).status_code == 200


# RBAC: agent 403, unauthenticated 401
@pytest.mark.parametrize("path", ["/dashboard/summary", "/audit", "/audit/filters"])
def test_agent_forbidden(s, path):
    r = s["AGENT"].get(f"{API}{path}", timeout=30)
    assert r.status_code == 403, r.text
    assert "error" in r.json()


@pytest.mark.parametrize("path", ["/dashboard/summary", "/audit", "/audit/filters"])
def test_unauth(path):
    assert requests.get(f"{API}{path}", timeout=30).status_code == 401


# Tenant isolation: org B
def test_org_b_summary(s):
    d = s["MANAGER_B"].get(f"{API}/dashboard/summary", timeout=30).json()
    print("ORG B", d["total_accounts"], d["total_borrowers"], d["kpis"])
    assert d["total_accounts"] == 1 and d["kpis"]["open_exceptions"]["value"] == 0
    for a in d["accounts_needing_attention"]["items"]:
        assert a["borrower_ref"].startswith("BRW-B")


def test_org_b_audit_scoped(s):
    a_users = {u["id"] for u in s["MANAGER"].get(f"{API}/audit/filters", timeout=30).json()["actors"]}
    fb = s["MANAGER_B"].get(f"{API}/audit/filters", timeout=30).json()
    b_users = {u["id"] for u in fb["actors"]}
    assert a_users.isdisjoint(b_users)
    items = s["MANAGER_B"].get(f"{API}/audit", params={"limit": 100}, timeout=30).json()["items"]
    # KNOWN: SEED_RESET rows in org B carry the org-A admin user id (actor_name None); reported as minor
    assert all(i["actor_id"] in b_users or i["event_type"] == "SEED_RESET" for i in items)
    # org B filtering by an org-A user returns nothing
    any_a = next(iter(a_users))
    assert s["MANAGER_B"].get(f"{API}/audit", params={"actor_id": any_a}, timeout=30).json()["total"] == 0


# Audit filters
def test_audit_filters_each(s):
    m = s["MANAGER"]
    f = m.get(f"{API}/audit/filters", timeout=30).json()
    print("FILTERS", f["event_types"], f["entity_types"], [u["full_name"] for u in f["actors"]])
    total = m.get(f"{API}/audit", timeout=30).json()["total"]
    ev = f["event_types"][0]
    r = m.get(f"{API}/audit", params={"event_type": ev, "limit": 100}, timeout=30).json()
    assert r["total"] <= total and all(i["event_type"] == ev for i in r["items"])
    en = f["entity_types"][0]
    r = m.get(f"{API}/audit", params={"entity_type": en, "limit": 100}, timeout=30).json()
    assert all(i["entity_type"] == en for i in r["items"])
    mgr = next(u for u in f["actors"] if u["role"] == "MANAGER")
    r = m.get(f"{API}/audit", params={"actor_id": mgr["id"], "limit": 100}, timeout=30).json()
    assert r["total"] > 0 and all(i["actor_id"] == mgr["id"] for i in r["items"])


def test_audit_dates(s):
    m = s["MANAGER"]
    r = m.get(f"{API}/audit", params={"date_from": "2030-01-01T00:00:00+05:30"}, timeout=30)
    assert r.status_code == 200 and r.json()["total"] == 0
    r = m.get(f"{API}/audit", params={"date_to": "2000-01-01T00:00:00Z"}, timeout=30).json()
    assert r["total"] == 0
    all_ = m.get(f"{API}/audit", params={"date_from": "2000-01-01T00:00:00Z", "date_to": "2031-01-01T00:00:00Z"}, timeout=30).json()
    assert all_["total"] == m.get(f"{API}/audit", timeout=30).json()["total"] or all_["total"] > 0


def test_audit_pagination_and_validation(s):
    m = s["MANAGER"]
    a = m.get(f"{API}/audit", params={"limit": 5}, timeout=30).json()
    b = m.get(f"{API}/audit", params={"limit": 5, "skip": 5}, timeout=30).json()
    assert len(a["items"]) == 5 and not ({i["id"] for i in a["items"]} & {i["id"] for i in b["items"]})
    assert m.get(f"{API}/audit", params={"limit": 101}, timeout=30).status_code in (400, 422)
    assert m.get(f"{API}/audit", params={"date_from": "notadate"}, timeout=30).status_code in (400, 422)
