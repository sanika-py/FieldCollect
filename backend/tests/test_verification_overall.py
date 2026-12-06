import pytest

from app.core import config
from app.verification.aggregate import overall_status
from database.seed import data as d
from tests.test_auth import BASE, client, login, prepare
from tests.test_verification_api import bid, run, upload

T = ["t1", "t2", "t3"]


def test_all_payments_verified_is_verified():
    out = overall_status(T, {"t1": "VERIFIED", "t2": "VERIFIED", "t3": "VERIFIED"})
    assert out["status"] == "VERIFIED" and (out["total"], out["with_result"], out["never_run"], out["reason"]) == (3, 3, 0, None)


def test_verified_plus_never_run_is_unverified():
    out = overall_status(["t1", "t2"], {"t1": "VERIFIED"})
    assert out["status"] == "UNVERIFIED" and (out["with_result"], out["never_run"], out["reason"]) == (1, 1, "PAYMENTS_NOT_VERIFIED")


def test_verified_plus_pending_is_pending_confirmation():
    assert overall_status(["t1", "t2"], {"t1": "VERIFIED", "t2": "PENDING_CONFIRMATION"})["status"] == "PENDING_CONFIRMATION"


def test_verified_plus_failed_is_failed():
    assert overall_status(["t1", "t2"], {"t1": "VERIFIED", "t2": "FAILED"})["status"] == "FAILED"


@pytest.mark.parametrize("other", ["FAILED", "DUPLICATE", "MISMATCH", "STALE_DATA", "UNVERIFIED", "PENDING_CONFIRMATION", "MANUAL_REVIEW"])
def test_no_unresolved_status_is_hidden_by_a_verified_payment(other):
    assert overall_status(["t1", "t2"], {"t1": "VERIFIED", "t2": other})["status"] == other


def test_multiple_unresolved_statuses_follow_the_documented_order():
    order = ["FAILED", "DUPLICATE", "MISMATCH", "STALE_DATA", "UNVERIFIED", "PENDING_CONFIRMATION", "MANUAL_REVIEW", "VERIFIED"]
    for i, high in enumerate(order):
        for low in order[i:]:
            assert overall_status(["a", "b"], {"a": low, "b": high})["status"] == high  # order of the payments does not matter
            assert overall_status(["a", "b"], {"a": high, "b": low})["status"] == high
    assert overall_status(["a", "b", "c"], {"a": "PENDING_CONFIRMATION", "b": "STALE_DATA", "c": "DUPLICATE"})["status"] == "DUPLICATE"
    assert overall_status(["a", "b", "c"], {"a": "PENDING_CONFIRMATION", "b": "VERIFIED"})["status"] == "UNVERIFIED"  # never-run c outranks pending


def test_no_payments_is_never_verified():
    out = overall_status([], {})
    assert out["status"] == "UNVERIFIED" and out["total"] == 0 and out["reason"] == "NO_PAYMENTS"
    assert overall_status([], {"stray": "VERIFIED"})["status"] == "UNVERIFIED"


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "DEMO_MODE", True)


async def views(m, ref, org="A"):
    ver = (await m.get(f"{BASE}/borrowers/{bid(ref, org)}/verification")).json()
    detail = (await m.get(f"{BASE}/borrowers/{bid(ref, org)}")).json()
    listing = {i["borrower_ref"]: i["verification_status"] for i in (await m.get(f"{BASE}/borrowers", params={"q": ref})).json()["items"]}
    return ver, detail, listing[ref]


def test_overall_status_from_real_records_end_to_end(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        async with client() as m:
            await login(m, "manager")
            ver, detail, listed = await views(m, "BRW-003")  # nothing verified yet
            assert (ver["overall_status"], detail["overall_verification"]["status"], listed) == ("UNVERIFIED", "UNVERIFIED", "UNVERIFIED")
            await run(m, "BRW-003")
            ver, detail, listed = await views(m, "BRW-003")
            assert (ver["overall_status"], detail["overall_verification"]["status"], listed) == ("VERIFIED", "VERIFIED", "VERIFIED")  # all payments verified
            assert ver["overall"]["with_result"] == ver["overall"]["total"] == 1
            # import adds a second BRW-003 payment that has never been verified
            assert (await upload(m)).status_code == 202
            ver, detail, listed = await views(m, "BRW-003")
            assert len(ver["transactions"]) == 2 and (ver["overall_status"], detail["overall_verification"]["status"], listed) == ("UNVERIFIED", "UNVERIFIED", "UNVERIFIED")
            assert (ver["overall"]["with_result"], ver["overall"]["never_run"]) == (1, 1) and detail["overall_verification"]["reason"] == "PAYMENTS_NOT_VERIFIED"
            by_ref = {t["txn_ref"]: t for t in ver["transactions"]}
            assert by_ref["303456789001"]["verification"]["status"] == "VERIFIED" and by_ref["745612389012"]["verification"] is None  # per-payment status unchanged
            await run(m, "BRW-003")
            assert (await views(m, "BRW-003"))[0]["overall_status"] == "VERIFIED"
            # a second BRW-002 payment with a bad reference makes the overall status FAILED while the first stays VERIFIED
            await run(m, "BRW-002")
            before = await db.verification_records.count_documents({})
            ver, _, listed = await views(m, "BRW-002")
            assert ver["overall_status"] == "FAILED" and listed == "FAILED"
            assert {t["txn_ref"]: t["verification"]["status"] for t in ver["transactions"]} == {"523456789012": "VERIFIED", "8123": "FAILED"}
            assert await db.verification_records.count_documents({}) == before  # reading never creates or alters records
            # a verified payment plus a pending one gives PENDING_CONFIRMATION
            first = await db.payment_transactions.find_one({"txn_ref": "NACH20261204004"})
            extra = {k: v for k, v in first.items() if k != "_id"}
            await db.payment_transactions.insert_one({**extra, "id": "extra-ok", "txn_ref": "654321098765", "mode": "UPI", "source_status": "SUCCESS", "amount_paise": 100000, "source_id": d.sid("source", "A", "SRC-UPI-A"), "txn_at": first["txn_at"].replace(day=1)})
            ver, _, listed = await views(m, "BRW-004")
            assert (ver["overall_status"], listed) == ("UNVERIFIED", "UNVERIFIED")
            await run(m, "BRW-004")
            ver, detail, listed = await views(m, "BRW-004")
            assert {t["txn_ref"]: t["verification"]["status"] for t in ver["transactions"]} == {"NACH20261204004": "PENDING_CONFIRMATION", "654321098765": "VERIFIED"}
            assert (ver["overall_status"], detail["overall_verification"]["status"], listed) == ("PENDING_CONFIRMATION", "PENDING_CONFIRMATION", "PENDING_CONFIRMATION")

    run_db(body)


def test_borrower_without_payments_is_not_verified(run_db, monkeypatch):
    async def body(db):
        await prepare(db, monkeypatch)
        await db.payment_transactions.delete_many({"loan_ref_reported": "LN-1001"})  # isolated test database only
        async with client() as m:
            await login(m, "manager")
            await run(m, "BRW-001")
            ver, detail, listed = await views(m, "BRW-001")
            assert ver["transactions"] == [] and (ver["overall_status"], detail["overall_verification"]["status"], listed) == ("UNVERIFIED", "UNVERIFIED", "UNVERIFIED")
            assert ver["overall"]["reason"] == "NO_PAYMENTS" and detail["latest_verification"] is None

    run_db(body)
