import inspect

import pytest

from app.audit import logger
from app.core.repository import APPEND_ONLY, AppendOnlyError, TenantRepo
from app.core.security import Actor
from database.seed import data as d
from database.seed.run import reset_demo_data
from tests.conftest import PASSWORDS

ORG_A, ORG_B = d.org_id("A"), d.org_id("B")
ACTOR = Actor(user_id="u1", role="ADMIN", organization_id=ORG_A)


def test_audit_module_exposes_no_update_or_delete():
    public = [n for n, v in vars(logger).items() if inspect.isfunction(v) and v.__module__ == logger.__name__ and not n.startswith("_")]
    assert public == ["log_event"]
    assert not [n for n in dir(logger) if any(w in n.lower() for w in ("update", "delete", "remove", "drop", "edit"))]
    repo_methods = [n for n in dir(TenantRepo) if not n.startswith("_")]
    assert not [n for n in repo_methods if "delete" in n or "remove" in n or "drop" in n]


def test_log_event_writes_a_complete_row_and_rejects_bad_input(run_db):
    async def body(db):
        event = await logger.log_event(db, ACTOR, "VERIFY", "VERIFICATION_RUN", "payment_transaction", "t1", {"status": None}, {"status": "VERIFIED"})
        row = await db.audit_logs.find_one({"id": event["id"]}, {"_id": 0})
        assert row["organization_id"] == ORG_A and row["actor"] == {"user_id": "u1", "role": "ADMIN"}
        assert row["stage"] == "VERIFY" and row["before"] == {"status": None} and row["after"] == {"status": "VERIFIED"} and row["at"]
        with pytest.raises(ValueError):
            await logger.log_event(db, ACTOR, "NOT_A_STAGE", "X", "y", "z")
        with pytest.raises(ValueError):
            await logger.log_event(db, ACTOR, "VERIFY", "", "y", "z")
        assert await db.audit_logs.count_documents({}) == 1

    run_db(body)


def test_tenant_repo_scopes_reads_and_blocks_cross_tenant_writes(run_db):
    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        repo_a, repo_b = TenantRepo(db, ORG_A), TenantRepo(db, ORG_B)
        assert len(await repo_a.find("borrowers")) == 6 and len(await repo_b.find("borrowers")) == 1
        b_borrower = (await repo_b.find("borrowers"))[0]
        assert await repo_a.find_one("borrowers", {"id": b_borrower["id"]}) is None
        assert await repo_a.count("loan_accounts") == 6
        with pytest.raises(ValueError):
            await repo_a.find("borrowers", {"organization_id": ORG_B})
        with pytest.raises(ValueError):
            await repo_a.insert("recovery_cases", {"id": "c", "organization_id": ORG_B})
        assert not await repo_a.update_one("borrowers", {"id": b_borrower["id"]}, {"full_name": "Hacked"})
        assert (await repo_b.find_one("borrowers", {"id": b_borrower["id"]}))["full_name"] == "Kavita Rao"
        with pytest.raises(ValueError):
            await repo_a.update_one("borrowers", {"borrower_ref": "BRW-001"}, {"organization_id": ORG_B})

    run_db(body)


def test_append_only_collections_cannot_be_updated(run_db):
    async def body(db):
        await reset_demo_data(db, PASSWORDS)
        repo = TenantRepo(db, ORG_A)
        assert {"audit_logs", "verification_records", "reconciliation_records", "recovery_recommendations"} <= APPEND_ONLY
        txn = (await repo.find("payment_transactions"))[0]
        with pytest.raises(AppendOnlyError):
            await repo.update_one("payment_transactions", {"id": txn["id"]}, {"amount_paise": 1})
        assert await repo.update_one("borrowers", {"borrower_ref": "BRW-001"}, {"phone_masked": "XXXXXX0000"})

    run_db(body)
