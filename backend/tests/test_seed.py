import pymongo
import pytest

from app.core.config import DEMO_NOW
from app.core.indexes import INDEXES, ensure_indexes
from app.core.money import rupees_to_paise
from database.seed import data as d
from database.seed.run import reset_demo_data
from tests.conftest import PASSWORDS

ORG_A, ORG_B = d.org_id("A"), d.org_id("B")


async def snapshot(db):
    out = {}
    for name in INDEXES:
        if name == "audit_logs":
            continue
        rows = await db[name].find({}, {"_id": 0}).sort("id", 1).to_list(None)
        out[name] = rows
    return out


def test_seed_counts_for_both_organisations(run_db):
    async def body(db):
        counts = await reset_demo_data(db, PASSWORDS)
        assert counts["organizations"] == 2
        assert await db.borrowers.count_documents({"organization_id": ORG_A}) == 6
        assert await db.loan_accounts.count_documents({"organization_id": ORG_A}) == 6
        assert await db.borrowers.count_documents({"organization_id": ORG_B}) == 1
        assert await db.loan_accounts.count_documents({"organization_id": ORG_B}) == 1
        assert await db.emi_schedule.count_documents({"organization_id": ORG_A}) == 72
        assert await db.users.count_documents({"organization_id": ORG_A}) == 3
        assert await db.users.count_documents({"organization_id": ORG_B}) == 1
        assert await db.payment_transactions.count_documents({"organization_id": ORG_A}) == 7
        assert await db.roles.count_documents({}) == 3
        return counts

    counts = run_db(body)
    print("SEED COUNTS:", counts)


def test_reseeding_twice_gives_identical_rows(run_db):
    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        first = await snapshot(db)
        await reset_demo_data(db, PASSWORDS)
        second = await snapshot(db)
        assert first == second
        assert sum(len(v) for v in first.values()) == 130
        return {k: len(v) for k, v in first.items()}

    print("ROWS PER COLLECTION:", run_db(body))


def test_every_money_field_is_integer_paise_and_documents_are_tenant_tagged(run_db):
    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        for name in INDEXES:
            if name in ("organizations", "roles", "audit_logs"):
                continue
            for doc in await db[name].find({}, {"_id": 0}).to_list(None):
                assert doc["organization_id"] in (ORG_A, ORG_B), name
                for key, value in doc.items():
                    if key.endswith("_paise") and value is not None:
                        assert type(value) is int, (name, key, value)
                assert not any(isinstance(v, float) for v in doc.values()), name

    run_db(body)


def test_every_business_index_starts_with_organization_id():
    for name, models in INDEXES.items():
        for model in models:
            first = list(model.document["key"].keys())[0]
            if name in ("organizations", "roles"):
                continue
            if name == "users" and model.document["name"] == "email_unique":
                continue
            assert first == "organization_id", (name, model.document["name"])


def test_scenario_positions_match_the_build_book(run_db):
    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        loans = {x["loan_ref"]: x async for x in db.loan_accounts.find({"organization_id": ORG_A}, {"_id": 0})}
        assert loans["LN-1001"]["dpd"] == 12 and loans["LN-1001"]["dpd_bucket"] == "1-30"
        assert loans["LN-1003"]["dpd"] == 45 and loans["LN-1003"]["dpd_bucket"] == "31-60"
        assert all(loans[k]["emi_paise"] == rupees_to_paise(v) for k, v in {"LN-1001": "8500", "LN-1002": "12000", "LN-1003": "6200", "LN-1004": "9000", "LN-1005": "7400", "LN-1006": "10000"}.items())
        txns = {(x["txn_ref"], x["source_id"]): x async for x in db.payment_transactions.find({"organization_id": ORG_A}, {"_id": 0})}
        t1 = next(v for (ref, _), v in txns.items() if ref == "412345678901")
        assert t1["amount_paise"] == 850000 and t1["source_status"] == "SUCCESS" and t1["txn_at"].date().isoformat() == "2026-12-02"
        assert await db.ledger_entries.count_documents({"organization_id": ORG_A, "utr": "412345678901"}) == 0
        ledger_002 = await db.ledger_entries.find_one({"organization_id": ORG_A, "utr": "523456789012"}, {"_id": 0})
        t2 = next(v for (ref, _), v in txns.items() if ref == "523456789012")
        assert t2["amount_paise"] - ledger_002["amount_paise"] == 50000
        dup = [v for (ref, _), v in txns.items() if ref == "634567890123"]
        assert len(dup) == 2 and dup[0]["source_id"] != dup[1]["source_id"]
        pending = next(v for (ref, _), v in txns.items() if ref.startswith("NACH"))
        assert pending["source_status"] == "PENDING" and pending["mode"] == "NACH"
        sources = {s["code"]: s async for s in db.transaction_sources.find({"organization_id": ORG_A}, {"_id": 0})}
        assert all(s["is_simulated"] is True for s in sources.values())
        assert (DEMO_NOW - sources["SRC-BANK-STALE"]["last_sync_at"]).days == 5
        assert (DEMO_NOW - sources["SRC-UPI-A"]["last_sync_at"]).total_seconds() < 24 * 3600
        agent_ids = {b["borrower_ref"]: b["assigned_agent_id"] async for b in db.borrowers.find({"organization_id": ORG_A}, {"_id": 0})}
        assert agent_ids["BRW-001"] and agent_ids["BRW-004"] is None

    run_db(body)


def test_duplicate_source_and_txn_ref_is_rejected(run_db):
    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        original = await db.payment_transactions.find_one({"organization_id": ORG_A, "txn_ref": "412345678901"}, {"_id": 0})
        clone = {**original, "id": "another-id"}
        with pytest.raises(pymongo.errors.DuplicateKeyError):
            await db.payment_transactions.insert_one(clone)
        same_ref_other_source = {**original, "id": "third-id", "source_id": "some-other-source"}
        await db.payment_transactions.insert_one(same_ref_other_source)

    run_db(body)


def test_other_unique_keys_and_open_exception_rule(run_db):
    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        borrower = await db.borrowers.find_one({"organization_id": ORG_A, "borrower_ref": "BRW-001"}, {"_id": 0})
        with pytest.raises(pymongo.errors.DuplicateKeyError):
            await db.borrowers.insert_one({**borrower, "id": "x1"})
        job = await db.import_jobs.find_one({"organization_id": ORG_A}, {"_id": 0})
        with pytest.raises(pymongo.errors.DuplicateKeyError):
            await db.import_jobs.insert_one({**job, "id": "x2"})
        base = dict(organization_id=ORG_A, loan_id="L", txn_id="T", exception_type="AMOUNT_DIFFERENCE", status="OPEN")
        await db.exceptions.insert_one({**base, "id": "e1"})
        with pytest.raises(pymongo.errors.DuplicateKeyError):
            await db.exceptions.insert_one({**base, "id": "e2", "status": "ASSIGNED"})
        await db.exceptions.update_one({"id": "e1"}, {"$set": {"status": "RESOLVED"}})
        await db.exceptions.insert_one({**base, "id": "e3"})
        await ensure_indexes(db)

    run_db(body)


def test_seed_passwords_are_hashed_and_verify(run_db):
    import bcrypt

    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        first = {u["email"]: u["password_hash"] async for u in db.users.find({}, {"_id": 0})}
        assert all(h.startswith("$2") for h in first.values())
        assert not any(p in h for h in first.values() for p in PASSWORDS.values())
        assert bcrypt.checkpw(b"test-agent-pw", first["agent@demo.fieldcollect"].encode())
        await reset_demo_data(db, PASSWORDS)
        assert first == {u["email"]: u["password_hash"] async for u in db.users.find({}, {"_id": 0})}

    run_db(body)
