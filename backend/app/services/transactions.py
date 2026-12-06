from typing import Optional

from app.core import clock, config
from app.core.errors import AppError
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.models.enums import VERIFICATION_SEVERITY
from app.verification.engine import present, verify_transaction

MAX_ROWS = 5000
TXN_FIELDS = ("id", "txn_ref", "mode", "amount_paise", "source_status", "txn_at", "ingested_at", "loan_ref_reported", "borrower_ref_reported")
SOURCE_FIELDS = ("id", "code", "name", "type", "is_simulated", "last_sync_at", "status")


def _not_found(what: str) -> AppError:
    return AppError(404, "NOT_FOUND", f"{what} not found.")


async def _loan_refs(repo: TenantRepo, actor: Actor, borrower_id: Optional[str]) -> Optional[list[str]]:
    scope = {"assigned_agent_id": actor.user_id} if actor.role == "AGENT" else {}
    if borrower_id:
        borrower = await repo.find_one("borrowers", {"id": borrower_id, **scope})
        if not borrower:
            raise _not_found("Borrower")
        borrowers = [borrower]
    elif scope:
        borrowers = await repo.find("borrowers", scope, limit=MAX_ROWS)
    else:
        return None
    loans = await repo.find("loan_accounts", {"borrower_id": {"$in": [b["id"] for b in borrowers]}}, limit=MAX_ROWS)
    return [l["loan_ref"] for l in loans]


async def _sources(repo: TenantRepo, txns: list[dict]) -> dict[str, dict]:
    ids = list({t["source_id"] for t in txns})
    return {s["id"]: s for s in await repo.find("transaction_sources", {"id": {"$in": ids}}, limit=200)} if ids else {}


async def _latest_records(repo: TenantRepo, txns: list[dict]) -> tuple[dict[str, dict], dict[str, int]]:
    records = await repo.find("verification_records", {"txn_id": {"$in": [t["id"] for t in txns]}}, sort=[("verified_at", -1)], limit=MAX_ROWS) if txns else []
    latest: dict[str, dict] = {}
    counts: dict[str, int] = {}
    for r in records:
        latest.setdefault(r["txn_id"], r)
        counts[r["txn_id"]] = counts.get(r["txn_id"], 0) + 1
    return latest, counts


def _txn_view(t: dict, source: Optional[dict], record: Optional[dict], runs: int) -> dict:
    return {
        **{k: t[k] for k in TXN_FIELDS}, "source": {k: source[k] for k in SOURCE_FIELDS} if source else None,
        "verification": present(record, t, source) if record else None, "verification_runs": runs,
    }


async def list_transactions(db, actor: Actor, borrower_id: Optional[str], skip: int, limit: int) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    refs = await _loan_refs(repo, actor, borrower_id)
    flt = {} if refs is None else {"loan_ref_reported": {"$in": refs}}
    total = await repo.count("payment_transactions", flt)
    txns = await repo.find("payment_transactions", flt, sort=[("txn_at", -1), ("txn_ref", 1)], skip=skip, limit=limit)
    sources, (latest, counts) = await _sources(repo, txns), await _latest_records(repo, txns)
    return {"items": [_txn_view(t, sources.get(t["source_id"]), latest.get(t["id"]), counts.get(t["id"], 0)) for t in txns], "total": total, "skip": skip, "limit": limit}


async def borrower_verification(db, actor: Actor, borrower_id: str) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    refs = await _loan_refs(repo, actor, borrower_id)
    borrower = await repo.find_one("borrowers", {"id": borrower_id})
    txns = await repo.find("payment_transactions", {"loan_ref_reported": {"$in": refs}}, sort=[("txn_at", -1), ("txn_ref", 1)], limit=MAX_ROWS) if refs else []
    sources, (latest, counts) = await _sources(repo, txns), await _latest_records(repo, txns)
    statuses = [latest[t["id"]]["status"] for t in txns if t["id"] in latest]
    overall = min(statuses, key=VERIFICATION_SEVERITY.index) if statuses else "UNVERIFIED"
    return {
        "borrower": {k: borrower[k] for k in ("id", "borrower_ref", "full_name")}, "overall_status": overall, "as_of": clock.now(), "freshness_hours": config.FRESHNESS_HOURS,
        "transactions": [_txn_view(t, sources.get(t["source_id"]), latest.get(t["id"]), counts.get(t["id"], 0)) for t in txns],
    }


async def get_verification(db, actor: Actor, verification_id: str) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    record = await repo.find_one("verification_records", {"id": verification_id})
    txn = await repo.find_one("payment_transactions", {"id": record["txn_id"]}) if record else None
    if not txn:
        raise _not_found("Verification")
    refs = await _loan_refs(repo, actor, None)
    if refs is not None and txn["loan_ref_reported"] not in refs:
        raise _not_found("Verification")
    return present(record, txn, await repo.find_one("transaction_sources", {"id": txn["source_id"]}))


async def run_verification(db, actor: Actor, borrower_id: Optional[str], txn_ids: Optional[list[str]]) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    if bool(borrower_id) == bool(txn_ids):
        raise AppError(422, "VALIDATION_ERROR", "Send exactly one of borrower_id or txn_ids.")
    refs = await _loan_refs(repo, actor, borrower_id)
    if borrower_id:
        txns = await repo.find("payment_transactions", {"loan_ref_reported": {"$in": refs}}, sort=[("txn_at", 1), ("txn_ref", 1)], limit=MAX_ROWS) if refs else []
    else:
        wanted = set(txn_ids)
        txns = await repo.find("payment_transactions", {"id": {"$in": list(wanted)}}, limit=len(wanted))
        if len(txns) != len(wanted) or (refs is not None and any(t["loan_ref_reported"] not in refs for t in txns)):
            raise _not_found("Transaction")
    results = [await verify_transaction(db, actor, t) for t in txns]
    counts: dict[str, int] = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {"results": results, "count": len(results), "counts_by_status": counts}
