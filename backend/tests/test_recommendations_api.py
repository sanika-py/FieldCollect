import pytest

from app.core import config
from tests.test_auth import BASE, client, login, prepare
from tests.test_verification_api import bid, floats_in


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)


async def prime(m):
    for n in range(1, 7):
        assert (await m.post(f"{BASE}/verification/run", json={"borrower_id": bid(f"BRW-00{n}")})).status_code == 200
    assert (await m.post(f"{BASE}/reconciliation/run", json={})).status_code == 200
    r = await m.post(f"{BASE}/recommendations/run", json={})
    assert r.status_code == 200, r.text
    return r.json()


async def recs(m, **params):
    out = (await m.get(f"{BASE}/recommendations", params=params)).json()
    return {i["borrower_ref"]: i for i in out["items"]}, out


def test_six_scenarios_reasons_and_no_proceed_while_blocked(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            summary = await prime(m)
            assert summary["processed"] == 6 and summary["new"] == 6
            by, out = await recs(m)
            assert {k: by[k]["action"] for k in ("BRW-001", "BRW-002", "BRW-003", "BRW-004", "BRW-005", "BRW-006")} == {
                "BRW-001": "HOLD", "BRW-002": "REVIEW", "BRW-003": "PROCEED", "BRW-004": "WAIT", "BRW-005": "INVESTIGATE", "BRW-006": "REFRESH_DATA"}
            assert by["BRW-004"]["reason_codes"] == ["PAYMENT_PENDING_CONFIRMATION"]
            for r in out["items"]:
                assert r["reason_codes"] and r["rule_version"] == "rec-v1" and r["change_conditions"] and r["evidence_refs"]
                if r["action"] == "PROCEED":
                    assert not r["unresolved"] and r["reason_codes"] == ["ALL_PAYMENTS_VERIFIED", "LEDGER_AGREES", "OVERDUE"]
                    assert {s["verification"] for s in r["source_records"]} <= {"VERIFIED"} and {s["reconciliation"] for s in r["source_records"]} == {"MATCHED"}
                else:
                    assert r["priority_score"] is None
            assert by["BRW-003"]["priority_score"] > 0 and by["BRW-003"]["requires_approval"] is False
            assert all(by[k]["requires_approval"] and by[k]["approval_state"] == "PENDING" for k in ("BRW-001", "BRW-002", "BRW-005"))
            assert out["items"][0]["action"] == "PROCEED"
            again = (await m.post(f"{BASE}/recommendations/run", json={})).json()
            assert again["unchanged"] == 6 and again["new"] == 0
            assert await db.recovery_recommendations.count_documents({}) == 6
            assert await db.audit_logs.count_documents({"event_type": "RECOMMEND"}) == 6
            assert not floats_in(out)
    run_db(body)


def test_approval_override_and_roles(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m, client() as a, client() as b:
            await login(m, "manager")
            await prime(m)
            by, _ = await recs(m)
            await login(a, "agent")
            for path in ("approve", "reject", "override"):
                assert (await a.post(f"{BASE}/recommendations/{by['BRW-001']['id']}/{path}", json={"reason": "agent trying it out", "action": "WAIT"})).status_code == 403
            assert (await m.post(f"{BASE}/recommendations/{by['BRW-003']['id']}/approve", json={})).status_code == 409
            assert (await m.post(f"{BASE}/recommendations/{by['BRW-001']['id']}/reject", json={"reason": "no"})).status_code == 422
            assert (await m.post(f"{BASE}/recommendations/{by['BRW-001']['id']}/override", json={"action": "WAIT", "reason": "long enough reason"})).status_code == 409
            assert (await m.post(f"{BASE}/recommendations/{by['BRW-005']['id']}/override", json={"action": "PROCEED", "reason": "long enough reason"})).status_code == 422
            assert (await m.post(f"{BASE}/recommendations/{by['BRW-005']['id']}/override", json={"action": "REVIEW", "reason": "short"})).status_code == 422
            ok = await m.post(f"{BASE}/recommendations/{by['BRW-005']['id']}/override", json={"action": "REVIEW", "reason": "Lender confirmed duplicate manually"})
            assert ok.status_code == 200 and ok.json()["decision"] == "OVERRIDDEN"
            assert (await m.post(f"{BASE}/recommendations/{by['BRW-005']['id']}/approve", json={})).status_code == 409
            ap = await m.post(f"{BASE}/recommendations/{by['BRW-001']['id']}/approve", json={"note": "Ledger sync confirmed by lender"})
            assert ap.status_code == 200
            after, _ = await recs(m)
            assert after["BRW-001"]["approval_state"] == "APPROVED" and after["BRW-001"]["contact_allowed"] is True and after["BRW-005"]["approval_state"] == "OVERRIDDEN" and after["BRW-005"]["effective_action"] == "REVIEW"
            assert after["BRW-005"]["contact_allowed"] is False and after["BRW-003"]["contact_allowed"] is True and after["BRW-002"]["contact_allowed"] is False
            assert await db.audit_logs.count_documents({"event_type": {"$in": ["RECOMMENDATION_OVERRIDDEN", "RECOMMENDATION_APPROVED"]}}) == 2
            await login(b, "manager_b")
            assert (await b.post(f"{BASE}/recommendations/{by['BRW-001']['id']}/approve", json={})).status_code == 404
            assert (await b.get(f"{BASE}/recommendations")).json()["items"] == []
    run_db(body)


def test_cases_activities_persist_and_contact_gate(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m, client() as a:
            await login(m, "manager")
            await prime(m)
            await login(a, "agent")
            cases = {c["borrower_ref"]: c for c in (await a.get(f"{BASE}/cases")).json()["items"]}
            assert set(cases) == {"BRW-001", "BRW-002", "BRW-003"}
            c3, c2, c1 = cases["BRW-003"]["id"], cases["BRW-002"]["id"], cases["BRW-001"]["id"]
            note = await a.post(f"{BASE}/cases/{c3}/activities", json={"type": "NOTE", "note": "Spoke to the family"})
            assert note.status_code == 201
            call = await a.post(f"{BASE}/cases/{c3}/activities", json={"type": "CALL", "outcome": "Answered", "note": "Will pay soon"})
            assert call.status_code == 201
            assert (await a.post(f"{BASE}/cases/{c2}/activities", json={"type": "CALL", "outcome": "x"})).json()["error"]["code"] == "RECOVERY_NOT_ALLOWED"
            assert (await a.post(f"{BASE}/cases/{c1}/activities", json={"type": "VISIT", "outcome": "x"})).status_code == 409
            assert (await a.post(f"{BASE}/cases/{c3}/activities", json={"type": "PROMISE_TO_PAY", "promised_amount": "5000.00", "promised_date": "2026-12-01"})).status_code == 422
            assert (await a.post(f"{BASE}/cases/{c3}/activities", json={"type": "PROMISE_TO_PAY", "promised_amount": "abc", "promised_date": "2026-12-20"})).status_code == 422
            promise = await a.post(f"{BASE}/cases/{c3}/activities", json={"type": "PROMISE_TO_PAY", "promised_amount": "5000.00", "promised_date": "2026-12-20"})
            assert promise.status_code == 201 and promise.json()["promised_amount_paise"] == 500000
            async with client() as again:
                await login(again, "agent")
                detail = (await again.get(f"{BASE}/cases/{c3}")).json()
                assert [x["type"] for x in detail["activities"]] == ["PROMISE_TO_PAY", "CALL", "NOTE"] and len(detail["checklist"]) >= 5
                assert detail["recommendation"]["action"] == "WAIT" and detail["recommendation"]["reason_codes"] == ["PROMISE_PENDING"]
                assert (await again.post(f"{BASE}/cases/{c3}/activities", json={"type": "CALL", "outcome": "x"})).status_code == 409
            esc = await a.post(f"{BASE}/cases/{c3}/escalate", json={"reason": "Borrower disputes the amount"})
            assert esc.status_code == 200 and esc.json()["status"] == "ESCALATED" and esc.json()["activities"][0]["type"] == "ESCALATION_REQUEST"
            assert (await a.post(f"{BASE}/cases", json={"loan_id": "x"})).status_code == 403
            assert (await a.post(f"{BASE}/cases/{c3}/assign", json={"agent_id": "x"})).status_code == 403
            assert await db.audit_logs.count_documents({"event_type": {"$in": ["CONTACT_BLOCKED", "CASE_ESCALATED", "ACTIVITY_CALL", "ACTIVITY_PROMISE_TO_PAY"]}}) == 6
    run_db(body)


def test_manager_case_lifecycle_and_tenant_isolation(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m, client() as b:
            await login(m, "manager")
            await prime(m)
            by, _ = await recs(m)
            loan_id = by["BRW-004"]["loan_id"]
            agent = (await m.get(f"{BASE}/exceptions/assignees")).json()["items"]
            agent_id = next(u["id"] for u in agent if u["role"] == "AGENT")
            made = await m.post(f"{BASE}/cases", json={"loan_id": loan_id, "agent_id": agent_id, "priority": "HIGH", "next_follow_up_at": "2026-12-08T09:00:00Z"})
            assert made.status_code == 201 and made.json()["status"] == "OPEN" and made.json()["priority"] == "HIGH"
            cid = made.json()["id"]
            assert (await m.post(f"{BASE}/cases", json={"loan_id": loan_id, "agent_id": agent_id})).status_code == 409
            assert (await m.post(f"{BASE}/cases/{cid}/assign", json={"agent_id": "nobody"})).status_code == 422
            assert (await m.post(f"{BASE}/cases/{cid}/follow-up", json={"next_follow_up_at": "2026-12-10T09:00:00Z"})).status_code == 200
            assert (await m.post(f"{BASE}/cases/{cid}/status", json={"status": "CLOSED"})).json()["status"] == "CLOSED"
            assert (await m.post(f"{BASE}/cases/{cid}/status", json={"status": "ESCALATED"})).status_code == 422
            await login(b, "manager_b")
            assert (await b.get(f"{BASE}/cases/{cid}")).status_code == 404
            assert (await b.post(f"{BASE}/cases", json={"loan_id": loan_id})).status_code == 404
            assert (await b.get(f"{BASE}/cases")).json()["items"] == []
    run_db(body)


def test_hardening_decisions_unique_escalate_once_and_activity_order(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m, client() as a:
            await login(m, "manager")
            await prime(m)
            by, _ = await recs(m)
            one = await m.post(f"{BASE}/recommendations/{by['BRW-001']['id']}/approve", json={})
            assert one.status_code == 200
            from app.core.indexes import INDEXES
            from pymongo.errors import DuplicateKeyError
            for spec in INDEXES["recommendation_decisions"]:
                await db.recommendation_decisions.create_indexes([spec])
            doc = await db.recommendation_decisions.find_one({"recommendation_id": by["BRW-001"]["id"]})
            doc.pop("_id")
            with pytest.raises(DuplicateKeyError):
                await db.recommendation_decisions.insert_one({**doc, "id": "other"})
            assert by["BRW-003"]["label"] == "Eligible for authorised follow-up"
            await login(a, "agent")
            cases = {c["borrower_ref"]: c["id"] for c in (await a.get(f"{BASE}/cases")).json()["items"]}
            c3 = cases["BRW-003"]
            for text in ("first", "second", "third"):
                assert (await a.post(f"{BASE}/cases/{c3}/activities", json={"type": "NOTE", "note": text})).status_code == 201
            assert (await a.post(f"{BASE}/cases/{c3}/escalate", json={"reason": "Borrower disputes the amount"})).status_code == 200
            again = await a.post(f"{BASE}/cases/{c3}/escalate", json={"reason": "Borrower disputes the amount"})
            assert again.status_code == 409 and again.json()["error"]["code"] == "ALREADY_ESCALATED"
            acts = (await a.get(f"{BASE}/cases/{c3}")).json()["activities"]
            assert [x.get("note") for x in acts] == ["Borrower disputes the amount", "third", "second", "first"]
            assert len({x["at"] for x in acts}) == 4
    run_db(body)


def test_follow_up_in_the_past_is_rejected_and_admin_has_no_recovery_role(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m, client() as ad:
            await login(m, "manager")
            await login(ad, "admin")
            await prime(m)
            case = (await m.get(f"{BASE}/cases")).json()["items"][0]
            past = await m.post(f"{BASE}/cases/{case['id']}/follow-up", json={"next_follow_up_at": "2026-11-01T10:00:00+05:30"})
            assert past.status_code == 422 and past.json()["error"]["code"] == "FOLLOW_UP_IN_PAST"
            assert (await m.post(f"{BASE}/cases/{case['id']}/follow-up", json={"next_follow_up_at": "2026-12-10T11:00:00+05:30"})).status_code == 200
            loan = case["loan_id"]
            assert (await m.post(f"{BASE}/cases", json={"loan_id": loan, "next_follow_up_at": "2020-01-01T00:00:00Z"})).status_code in (409, 422)
            for method, path in (("GET", "/cases"), ("GET", f"/cases/{case['id']}"), ("POST", f"/cases/{case['id']}/status"), ("POST", f"/cases/{case['id']}/escalate"), ("GET", "/recommendations")):
                assert (await ad.request(method, f"{BASE}{path}", json={} if method == "POST" else None)).status_code == 403, path
    run_db(body)
