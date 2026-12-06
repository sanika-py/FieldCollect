from datetime import datetime, timezone
from typing import Optional

from app.audit.logger import log_event
from app.core.errors import AppError
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.services.reconciliation import ASSIGNABLE_ROLES, MAX_ROWS, _context, _not_found, present_record


async def _present(repo: TenantRepo, exc: dict) -> dict:
    txn = await repo.find_one("payment_transactions", {"id": exc["txn_id"]})
    loan = await repo.find_one("loan_accounts", {"id": exc["loan_id"]})
    borrower = await repo.find_one("borrowers", {"id": loan["borrower_id"]}) if loan else None
    source = await repo.find_one("transaction_sources", {"id": txn["source_id"]}) if txn else None
    people = {}
    for uid in {exc.get("assigned_to"), exc.get("resolved_by")} - {None}:
        user = await repo.find_one("users", {"id": uid}, {"_id": 0, "id": 1, "full_name": 1, "role": 1})
        people[uid] = {"id": uid, "full_name": user["full_name"], "role": user["role"]} if user else {"id": uid, "full_name": "Unknown user", "role": None}
    d = exc.get("details") or {}
    return {
        "id": exc["id"], "exception_type": exc["exception_type"], "status": exc["status"], "summary": d.get("summary"), "diff_paise": d.get("diff_paise"),
        "source_amount_paise": d.get("source_amount_paise"), "ledger_amount_paise": d.get("ledger_amount_paise"), "opened_at": exc["created_at"], "reconciliation_id": exc["reconciliation_id"],
        "borrower": {"id": borrower["id"], "borrower_ref": borrower["borrower_ref"], "full_name": borrower["full_name"]} if borrower else None, "loan_ref": loan["loan_ref"] if loan else None,
        "txn_ref": txn["txn_ref"] if txn else None, "source_code": source["code"] if source else None, "assigned_to": people.get(exc.get("assigned_to")),
        "resolution_note": exc.get("resolution_note"), "evidence_refs": exc.get("evidence_refs", []), "resolved_by": people.get(exc.get("resolved_by")), "resolved_at": exc.get("resolved_at"),
    }


async def list_exceptions(db, actor: Actor, status: Optional[str], exception_type: Optional[str], borrower_id: Optional[str], skip: int, limit: int) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    flt: dict = {}
    if status:
        flt["status"] = status
    if exception_type:
        flt["exception_type"] = exception_type
    if borrower_id:
        loans = await repo.find("loan_accounts", {"borrower_id": borrower_id}, limit=100)
        flt["loan_id"] = {"$in": [l["id"] for l in loans]}
    total = await repo.count("exceptions", flt)
    rows = await repo.find("exceptions", flt, sort=[("created_at", -1), ("id", 1)], skip=skip, limit=limit)
    summary = {s: await repo.count("exceptions", {"status": s}) for s in ("OPEN", "ASSIGNED", "RESOLVED")}
    return {"items": [await _present(repo, e) for e in rows], "total": total, "skip": skip, "limit": limit, "summary": summary}


async def get_exception(db, actor: Actor, exception_id: str) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    exc = await repo.find_one("exceptions", {"id": exception_id})
    if not exc:
        raise _not_found("Exception")
    record = await repo.find_one("reconciliation_records", {"id": exc["reconciliation_id"]}) if exc.get("reconciliation_id") else None
    events = await repo.find("audit_logs", {"entity_id": exception_id}, sort=[("at", 1)], limit=100)
    return {**await _present(repo, exc), "reconciliation": present_record(record, await _context(repo, record)) if record else None,
            "history": [{"event_type": ev["event_type"], "at": ev["at"], "actor": ev.get("actor"), "after": ev.get("after")} for ev in events]}


async def assignees(db, actor: Actor) -> list[dict]:
    repo = TenantRepo(db, actor.organization_id)
    users = await repo.find("users", {"active": True, "role": {"$in": list(ASSIGNABLE_ROLES)}}, sort=[("full_name", 1)], limit=100, projection={"_id": 0, "id": 1, "full_name": 1, "role": 1})
    return users


async def assign(db, actor: Actor, exception_id: str, assignee_id: str) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    exc = await repo.find_one("exceptions", {"id": exception_id})
    if not exc:
        raise _not_found("Exception")
    if exc["status"] == "RESOLVED":
        raise AppError(409, "ALREADY_RESOLVED", "This exception is already resolved.")
    user = await repo.find_one("users", {"id": assignee_id, "active": True, "role": {"$in": list(ASSIGNABLE_ROLES)}})
    if not user:
        raise AppError(422, "INVALID_ASSIGNEE", "Choose an active manager or agent of your organisation.")
    if not await repo.update_one("exceptions", {"id": exception_id, "status": {"$in": ["OPEN", "ASSIGNED"]}}, {"status": "ASSIGNED", "assigned_to": user["id"], "updated_at": datetime.now(timezone.utc)}):
        raise AppError(409, "ALREADY_RESOLVED", "This exception was resolved while you were assigning it.")
    await log_event(db, actor, "RECONCILE", "EXCEPTION_ASSIGNED", "exception", exception_id, {"status": exc["status"], "assigned_to": exc.get("assigned_to")}, {"status": "ASSIGNED", "assigned_to": user["id"], "assignee_name": user["full_name"]})
    return await get_exception(db, actor, exception_id)


async def resolve(db, actor: Actor, exception_id: str, note: str, evidence_refs: list[str]) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    exc = await repo.find_one("exceptions", {"id": exception_id})
    if not exc:
        raise _not_found("Exception")
    if exc["status"] == "RESOLVED":
        raise AppError(409, "ALREADY_RESOLVED", "This exception is already resolved.")
    now = datetime.now(timezone.utc)
    if not await repo.update_one("exceptions", {"id": exception_id, "status": {"$in": ["OPEN", "ASSIGNED"]}}, {"status": "RESOLVED", "resolution_note": note, "evidence_refs": evidence_refs, "resolved_by": actor.user_id, "resolved_at": now, "updated_at": now}):
        raise AppError(409, "ALREADY_RESOLVED", "This exception is already resolved.")
    await log_event(db, actor, "RECONCILE", "EXCEPTION_RESOLVED", "exception", exception_id, {"status": exc["status"], "assigned_to": exc.get("assigned_to")},
                    {"status": "RESOLVED", "resolution_note": note, "evidence_refs": evidence_refs, "resolved_by": actor.user_id})
    return await get_exception(db, actor, exception_id)
