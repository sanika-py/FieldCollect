from typing import Optional

from app.core import clock, config
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.models.enums import VERIFICATION_SEVERITY, dpd_bucket
from app.verification.aggregate import overall_status
from app.services.loan import present_loan

MAX_ROWS = 5000
SOURCE_FIELDS = ("id", "code", "name", "type", "is_simulated", "last_sync_at", "status")
TXN_FIELDS = ("id", "txn_ref", "source_id", "loan_ref_reported", "amount_paise", "mode", "source_status", "txn_at", "ingested_at")


def _scope(actor: Actor) -> dict:
    return {"assigned_agent_id": actor.user_id} if actor.role == "AGENT" else {}


def _by(rows: list[dict], key: str) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row[key], []).append(row)
    return grouped


def _latest_status(records: list[dict]) -> dict[str, str]:
    latest: dict[str, dict] = {}
    for r in records:
        if r["txn_id"] not in latest or (r["verified_at"], r["created_at"]) > (latest[r["txn_id"]]["verified_at"], latest[r["txn_id"]]["created_at"]):
            latest[r["txn_id"]] = r
    return {txn_id: r["status"] for txn_id, r in latest.items()}


def _overall(txns: list[dict], records_by_txn: dict[str, list[dict]]) -> dict:
    flat = [r for t in txns for r in records_by_txn.get(t["id"], [])]
    return overall_status([t["id"] for t in txns], _latest_status(flat))


def _last_payment(txns: list[dict]) -> Optional[dict]:
    paid = [t for t in txns if t["source_status"] == "SUCCESS"]
    if not paid:
        return None
    last = max(paid, key=lambda t: t["txn_at"])
    return {"amount_paise": last["amount_paise"], "txn_at": last["txn_at"], "txn_ref": last["txn_ref"]}


def _matches_text(q: str, borrower: dict, loan_refs: list[str]) -> bool:
    needle = q.strip().lower()
    return any(needle in value.lower() for value in (borrower["full_name"], borrower["borrower_ref"], *loan_refs))


async def list_borrowers(db, actor: Actor, filters: dict, skip: int, limit: int) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    clauses = [_scope(actor)] if actor.role == "AGENT" else []
    if filters.get("agent"):
        clauses.append({"assigned_agent_id": None if filters["agent"] == "unassigned" else filters["agent"]})
    borrowers = await repo.find("borrowers", {"$and": clauses} if clauses else {}, sort=[("borrower_ref", 1)], limit=MAX_ROWS)
    ids = [b["id"] for b in borrowers]
    loans = _by(await repo.find("loan_accounts", {"borrower_id": {"$in": ids}}, limit=MAX_ROWS), "borrower_id") if ids else {}
    loan_refs = [l["loan_ref"] for group in loans.values() for l in group]
    txns = _by(await repo.find("payment_transactions", {"loan_ref_reported": {"$in": loan_refs}}, limit=MAX_ROWS), "loan_ref_reported") if loan_refs else {}
    txn_ids = [t["id"] for group in txns.values() for t in group]
    records = _by(await repo.find("verification_records", {"txn_id": {"$in": txn_ids}}, limit=MAX_ROWS), "txn_id") if txn_ids else {}
    agents = {u["id"]: {"id": u["id"], "full_name": u["full_name"]} for u in await repo.find("users", {"role": "AGENT", "active": True}, limit=200)}

    rows = []
    for b in borrowers:
        own_loans = loans.get(b["id"], [])
        own_txns = [t for l in own_loans for t in txns.get(l["loan_ref"], [])]
        worst_dpd = max((l["dpd"] for l in own_loans), default=0)
        rows.append({
            "id": b["id"], "borrower_ref": b["borrower_ref"], "full_name": b["full_name"], "phone_masked": b["phone_masked"],
            "loan_refs": [l["loan_ref"] for l in own_loans], "loan_statuses": sorted({l["status"] for l in own_loans}),
            "outstanding_paise": sum(l["ledger_balance_paise"] for l in own_loans), "last_payment": _last_payment(own_txns),
            "verification_status": _overall(own_txns, records)["status"], "dpd": worst_dpd, "dpd_bucket": dpd_bucket(worst_dpd),
            "agent": agents.get(b["assigned_agent_id"]), "is_synthetic": b["is_synthetic"], "source": "simulated",
        })
    if filters.get("q"):
        rows = [r for r, b in zip(rows, borrowers) if _matches_text(filters["q"], b, r["loan_refs"])]
    if filters.get("status"):
        rows = [r for r in rows if filters["status"] in r["loan_statuses"]]
    if filters.get("dpd_bucket"):
        rows = [r for r in rows if r["dpd_bucket"] == filters["dpd_bucket"]]
    if filters.get("verification"):
        rows = [r for r in rows if r["verification_status"] == filters["verification"]]
    page = [{k: v for k, v in r.items() if k != "loan_statuses"} for r in rows[skip : skip + limit]]
    return {"items": page, "total": len(rows), "skip": skip, "limit": limit, "agents": [] if actor.role == "AGENT" else sorted(agents.values(), key=lambda a: a["full_name"])}


def _clean(doc: dict) -> dict:
    return {k: v for k, v in doc.items() if k != "organization_id"}


async def get_borrower_360(db, actor: Actor, borrower_id: str) -> Optional[dict]:
    repo = TenantRepo(db, actor.organization_id)
    b = await repo.find_one("borrowers", {"id": borrower_id, **_scope(actor)})
    if not b:
        return None
    loans = await repo.find("loan_accounts", {"borrower_id": b["id"]}, sort=[("loan_ref", 1)], limit=100)
    loan_ids = [l["id"] for l in loans]
    refs = [l["loan_ref"] for l in loans]
    rows = _by(await repo.find("emi_schedule", {"loan_id": {"$in": loan_ids}}, limit=MAX_ROWS), "loan_id")
    txns = await repo.find("payment_transactions", {"loan_ref_reported": {"$in": refs}}, sort=[("txn_at", -1)], limit=MAX_ROWS)
    sources = {s["id"]: s for s in await repo.find("transaction_sources", {"id": {"$in": list({t["source_id"] for t in txns})}}, limit=100)}
    ledger_by_utr = {(e["loan_id"], e["utr"]): e for e in await repo.find("ledger_entries", {"loan_id": {"$in": loan_ids}}, limit=MAX_ROWS)}
    loan_id_of = {l["loan_ref"]: l["id"] for l in loans}
    records = await repo.find("verification_records", {"txn_id": {"$in": [t["id"] for t in txns]}}, sort=[("verified_at", -1), ("created_at", -1)], limit=MAX_ROWS)
    reconciliation = await repo.find("reconciliation_records", {"loan_id": {"$in": loan_ids}}, sort=[("created_at", -1)], limit=200)
    cases = await repo.find("recovery_cases", {"loan_id": {"$in": loan_ids}}, limit=100)
    activities = await repo.find("recovery_activities", {"case_id": {"$in": [c["id"] for c in cases]}}, sort=[("at", -1)], limit=200)
    recommendations = await repo.find("recovery_recommendations", {"loan_id": {"$in": loan_ids}}, sort=[("generated_at", -1)], limit=1)
    latest_by_txn: dict[str, dict] = {}
    for r in records:
        latest_by_txn.setdefault(r["txn_id"], r)
    worst = min(latest_by_txn.values(), key=lambda r: VERIFICATION_SEVERITY.index(r["status"])) if latest_by_txn else None
    agent = await repo.find_one("users", {"id": b["assigned_agent_id"]}) if b["assigned_agent_id"] else None

    payments = []
    for t in txns:
        entry = ledger_by_utr.get((loan_id_of[t["loan_ref_reported"]], t["txn_ref"]))
        source = sources.get(t["source_id"], {})
        payments.append({**{k: t[k] for k in TXN_FIELDS}, "source_name": source.get("name"), "source_code": source.get("code"),
                         "ledger_amount_paise": entry["amount_paise"] if entry else None, "in_lender_ledger": bool(entry)})
    return {
        "profile": {**{k: b[k] for k in ("id", "borrower_ref", "full_name", "phone_masked", "pan_masked", "aadhaar_masked", "is_synthetic")},
                    "agent": {"id": agent["id"], "full_name": agent["full_name"]} if agent else None, "source": "simulated"},
        "loans": [present_loan(l, rows.get(l["id"], [])) for l in loans],
        "payments": payments,
        "verifications": [_clean(r) for r in records],
        "latest_verification": _clean(worst) if worst else None,
        "overall_verification": overall_status([t["id"] for t in txns], _latest_status(records)),
        "reconciliation": [_clean(r) for r in reconciliation],
        "activities": [_clean(a) for a in activities],
        "recommendation": _clean(recommendations[0]) if recommendations else None,
        "sync": {"as_of": clock.now(), "freshness_hours": config.FRESHNESS_HOURS, "ledger": [{"loan_ref": l["loan_ref"], "ledger_synced_at": l["ledger_synced_at"]} for l in loans],
                 "sources": [{k: s[k] for k in SOURCE_FIELDS} for s in sources.values()]},
    }
