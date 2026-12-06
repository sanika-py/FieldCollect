import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from pymongo.errors import DuplicateKeyError

from app.audit.logger import log_event
from app.core import clock, config
from app.core.errors import AppError
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.models.entities import ExceptionRecord, ReconciliationRecord
from app.reconciliation.engine import reconcile_loan

MAX_ROWS = 5000
OPEN_STATES = ["OPEN", "ASSIGNED"]
ASSIGNABLE_ROLES = ("MANAGER", "AGENT")


def _not_found(what: str) -> AppError:
    return AppError(404, "NOT_FOUND", f"{what} not found.")


async def _context(repo: TenantRepo, record: dict) -> dict:
    txn = await repo.find_one("payment_transactions", {"id": record["txn_id"]})
    loan = await repo.find_one("loan_accounts", {"id": record["loan_id"]})
    borrower = await repo.find_one("borrowers", {"id": loan["borrower_id"]}) if loan else None
    entry = await repo.find_one("ledger_entries", {"id": record["ledger_entry_id"]}) if record.get("ledger_entry_id") else None
    source = await repo.find_one("transaction_sources", {"id": txn["source_id"]}) if txn else None
    return {"txn": txn, "loan": loan, "borrower": borrower, "entry": entry, "source": source}


def _row(key: str, label: str, kind: str, source, ledger, state: str) -> dict:
    return {"key": key, "label": label, "kind": kind, "source_value": source, "ledger_value": ledger, "state": state}


def comparison_rows(record: dict, c: dict) -> list[dict]:
    txn, entry, loan = c["txn"], c["entry"], c["loan"]
    if not entry:
        return [_row("reference", "Reference (UTR)", "text", txn["txn_ref"], None, "MISSING"), _row("amount", "Amount", "paise", txn["amount_paise"], None, "MISSING"),
                _row("date", "Date", "datetime", txn["txn_at"], None, "MISSING"), _row("loan", "Loan", "text", txn["loan_ref_reported"], None, "MISSING")]
    same_amount = txn["amount_paise"] == entry["amount_paise"]
    near = abs(entry["posted_at"] - txn["txn_at"]) <= timedelta(days=1)
    return [
        _row("reference", "Reference (UTR)", "text", txn["txn_ref"], entry["utr"], "MATCH" if txn["txn_ref"] == entry["utr"].strip().upper() else "DIFFERENT"),
        _row("amount", "Amount", "paise", txn["amount_paise"], entry["amount_paise"], "MATCH" if same_amount else "DIFFERENT"),
        _row("date", "Date", "datetime", txn["txn_at"], entry["posted_at"], "MATCH" if near else "DIFFERENT"),
        _row("loan", "Loan", "text", txn["loan_ref_reported"], loan["loan_ref"] if loan else None, "MATCH" if loan and loan["loan_ref"] == txn["loan_ref_reported"] else "DIFFERENT"),
    ]


def present_record(record: dict, c: dict) -> dict:
    txn, entry, source, loan, borrower = c["txn"], c["entry"], c["source"], c["loan"], c["borrower"]
    details = record.get("details") or {}
    return {
        "id": record["id"], "status": record["status"], "match_type": record.get("match_type"), "match_confidence": record.get("match_confidence"), "notes": record["notes"],
        "diff_paise": record["diff_paise"], "allocation": record["allocation"], "balance_state": details.get("balance_state"), "balance": details.get("balance"),
        "source_status": details.get("source_status"), "duplicate_copy": details.get("duplicate_copy", False), "created_at": record["created_at"], "engine": details.get("engine"),
        "borrower": {"id": borrower["id"], "borrower_ref": borrower["borrower_ref"], "full_name": borrower["full_name"]} if borrower else None, "loan_ref": loan["loan_ref"] if loan else None,
        "txn": {"id": txn["id"], "txn_ref": txn["txn_ref"], "amount_paise": txn["amount_paise"], "mode": txn["mode"], "source_status": txn["source_status"], "txn_at": txn["txn_at"],
                "source": {"code": source["code"], "name": source["name"], "is_simulated": source["is_simulated"], "last_sync_at": source["last_sync_at"], "status": source["status"]} if source else None},
        "ledger": {"id": entry["id"], "ledger_ref": entry["ledger_ref"], "utr": entry["utr"], "amount_paise": entry["amount_paise"], "posted_at": entry["posted_at"], "is_simulated": entry["is_simulated"]} if entry else None,
        "comparison": comparison_rows(record, c),
    }


async def run_reconciliation(db, actor: Actor, borrower_id: Optional[str]) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    if borrower_id:
        borrower = await repo.find_one("borrowers", {"id": borrower_id})
        if not borrower:
            raise _not_found("Borrower")
    loans = await repo.find("loan_accounts", {"borrower_id": borrower_id} if borrower_id else {}, sort=[("loan_ref", 1)], limit=MAX_ROWS)
    org = await db.organizations.find_one({"id": actor.organization_id}) or {}
    rules = (org.get("config") or {}).get("allocation_rules")
    sources = {s["id"]: s for s in await repo.find("transaction_sources", limit=200)}
    now = clock.now()
    out = {"records": [], "exceptions_opened": [], "exceptions_existing": 0, "exceptions_already_resolved": 0}
    for loan in loans:
        txns = await repo.find("payment_transactions", {"loan_ref_reported": loan["loan_ref"]}, limit=MAX_ROWS)
        entries = await repo.find("ledger_entries", {"loan_id": loan["id"]}, limit=MAX_ROWS)
        refs = list({t["txn_ref"] for t in txns})
        same = await repo.find("payment_transactions", {"txn_ref": {"$in": refs}}, limit=MAX_ROWS) if refs else []
        groups: dict[str, list[dict]] = {}
        for t in same:
            groups.setdefault(t["txn_ref"], []).append(t)
        for res in reconcile_loan(loan, txns, entries, sources, groups, now, config.FRESHNESS_HOURS, rules):
            stamp = datetime.now(timezone.utc)
            rec = ReconciliationRecord(id=str(uuid.uuid4()), created_at=stamp, updated_at=stamp, organization_id=actor.organization_id, **res["record"]).model_dump()
            await repo.insert("reconciliation_records", rec)
            await log_event(db, actor, "RECONCILE", "RECONCILE", "reconciliation_record", rec["id"], None,
                            {"txn_id": rec["txn_id"], "status": rec["status"], "diff_paise": rec["diff_paise"], "match_confidence": rec["match_confidence"], "exceptions": [e["type"] for e in res["exceptions"]], "engine": res["record"]["details"]["engine"]})
            for exc in res["exceptions"]:
                key = {"loan_id": loan["id"], "txn_id": rec["txn_id"], "exception_type": exc["type"]}
                if await repo.find_one("exceptions", {**key, "status": {"$in": OPEN_STATES}}):
                    out["exceptions_existing"] += 1
                    continue
                if await repo.find_one("exceptions", {**key, "status": "RESOLVED", "fingerprint": exc["fingerprint"]}):
                    out["exceptions_already_resolved"] += 1
                    continue
                doc = ExceptionRecord(id=str(uuid.uuid4()), created_at=stamp, updated_at=stamp, organization_id=actor.organization_id, loan_id=loan["id"], txn_id=rec["txn_id"], reconciliation_id=rec["id"],
                                      exception_type=exc["type"], status="OPEN", assigned_to=None, resolution_note=None, evidence_refs=[], resolved_by=None, resolved_at=None, fingerprint=exc["fingerprint"],
                                      details={k: exc[k] for k in ("summary", "diff_paise", "source_amount_paise", "ledger_amount_paise")}).model_dump()
                try:
                    await repo.insert("exceptions", doc)
                except DuplicateKeyError:
                    out["exceptions_existing"] += 1
                    continue
                await log_event(db, actor, "RECONCILE", "EXCEPTION_OPENED", "exception", doc["id"], None, {"type": doc["exception_type"], "loan_id": loan["id"], "txn_id": rec["txn_id"], "diff_paise": exc["diff_paise"]})
                out["exceptions_opened"].append(doc["id"])
            out["records"].append(present_record(rec, await _context(repo, rec)))
    out["count"] = len(out["records"])
    out["counts_by_status"] = {}
    for r in out["records"]:
        out["counts_by_status"][r["status"]] = out["counts_by_status"].get(r["status"], 0) + 1
    out["exceptions_opened_count"] = len(out["exceptions_opened"])
    return out


async def list_reconciliation(db, actor: Actor, borrower_id: Optional[str], status: Optional[str], skip: int, limit: int) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    flt: dict = {}
    if borrower_id:
        loans = await repo.find("loan_accounts", {"borrower_id": borrower_id}, limit=100)
        flt["loan_id"] = {"$in": [l["id"] for l in loans]}
    rows = await repo.find("reconciliation_records", flt, sort=[("created_at", -1)], limit=MAX_ROWS)
    latest: dict[str, dict] = {}
    for r in rows:
        latest.setdefault(r["txn_id"], r)
    picked = [r for r in latest.values() if not status or r["status"] == status]
    picked.sort(key=lambda r: r["created_at"], reverse=True)
    return {"items": [present_record(r, await _context(repo, r)) for r in picked[skip: skip + limit]], "total": len(picked), "skip": skip, "limit": limit}


async def get_reconciliation(db, actor: Actor, record_id: str) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    record = await repo.find_one("reconciliation_records", {"id": record_id})
    if not record:
        raise _not_found("Reconciliation record")
    return present_record(record, await _context(repo, record))
