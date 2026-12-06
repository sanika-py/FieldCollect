import uuid
from datetime import datetime, timezone

from app.audit.logger import log_event
from app.core import clock, config
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.models.entities import VerificationRecord
from app.models.enums import VERIFICATION_SEVERITY
from app.verification.rules import CHECKS, RULE_VERSION, Context, find_duplicates

FAIL_STATUS = {
    "utr_format": "FAILED",
    "source_registered_active": "UNVERIFIED",
    "loan_borrower_match": "MISMATCH",
    "freshness": "STALE_DATA",
    "evidence_sufficiency": "UNVERIFIED",
    "amount_sanity": "FAILED",
    "timestamp_sanity": "MANUAL_REVIEW",
    "source_availability": "UNVERIFIED",
}

VERIFIED_NOTE = "all 10 checks passed on the simulated source record. This does not confirm the lender ledger; reconciliation does that."


def outcome_for(name: str, ctx: Context) -> str:
    if name == "source_status":
        return "PENDING_CONFIRMATION" if ctx.txn["source_status"] == "PENDING" else "FAILED"
    if name == "duplicate_check":
        return "DUPLICATE" if find_duplicates(ctx.txn, ctx.others)["exact"] else "MANUAL_REVIEW"
    if name == "freshness" and not (ctx.source and ctx.source["last_sync_at"]):
        return "UNVERIFIED"
    return FAIL_STATUS[name]


def evaluate(ctx: Context) -> dict:
    checks = [check(ctx) for check in CHECKS]
    failed = [c for c in checks if not c["passed"]]
    if not failed:
        return {"status": "VERIFIED", "checks": checks, "failed_checks": [], "explanation": f"Verified: {VERIFIED_NOTE}"}
    status = min((outcome_for(c["name"], ctx) for c in failed), key=VERIFICATION_SEVERITY.index)
    reasons = " ".join(c["detail"] for c in failed)
    return {"status": status, "checks": checks, "failed_checks": [c["name"] for c in failed], "explanation": f"{status.replace('_', ' ').capitalize()}: {reasons}"}


async def load_context(repo: TenantRepo, txn: dict) -> Context:
    source = await repo.find_one("transaction_sources", {"id": txn["source_id"]})
    loan = await repo.find_one("loan_accounts", {"loan_ref": txn["loan_ref_reported"]})
    borrower = await repo.find_one("borrowers", {"id": loan["borrower_id"]}) if loan else None
    others = await repo.find("payment_transactions", {"$or": [{"txn_ref": txn["txn_ref"]}, {"loan_ref_reported": txn["loan_ref_reported"]}], "id": {"$ne": txn["id"]}}, limit=500)
    return Context(txn=txn, source=source, loan=loan, borrower=borrower, others=others, now=clock.now(), freshness_hours=config.FRESHNESS_HOURS)


def present(record: dict, txn: dict, source: dict | None) -> dict:
    return {
        "verification_id": record["id"], "txn_id": txn["id"], "txn_ref": txn["txn_ref"], "borrower_ref": txn["borrower_ref_reported"], "loan_ref": txn["loan_ref_reported"],
        "status": record["status"], "checks": record["checks"], "failed_checks": record["failed_checks"],
        "source_refs": [source["code"] if source else "UNKNOWN-SOURCE", txn["txn_ref"]], "verified_at": record["verified_at"],
        "explanation": record["explanation"], "rule_version": record["rule_version"], "is_simulated": bool(source and source["is_simulated"]),
    }


async def verify_transaction(db, actor: Actor, txn: dict) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    ctx = await load_context(repo, txn)
    result = evaluate(ctx)
    now = datetime.now(timezone.utc)
    record = VerificationRecord(
        id=str(uuid.uuid4()), created_at=now, updated_at=now, organization_id=actor.organization_id, txn_id=txn["id"], status=result["status"], checks=result["checks"],
        failed_checks=result["failed_checks"], evidence_refs=[txn["id"], txn["source_id"]], explanation=result["explanation"], verified_at=now, rule_version=RULE_VERSION,
    ).model_dump()
    await repo.insert("verification_records", record)
    await log_event(db, actor, "VERIFY", "VERIFY", "verification_record", record["id"], None,
                    {"txn_id": txn["id"], "txn_ref": txn["txn_ref"], "status": result["status"], "failed_checks": result["failed_checks"], "rule_version": RULE_VERSION})
    return present(record, txn, ctx.source)
