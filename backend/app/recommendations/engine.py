import hashlib
import uuid
from datetime import date, datetime, timezone
from typing import Optional

from app.audit.logger import log_event
from app.core import clock
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.models.entities import RecoveryRecommendation
from app.recommendations.rules import RULE_VERSION, evaluate, priority_score


def _latest(rows: list[dict], key: str = "txn_id") -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in sorted(rows, key=lambda r: (r.get("verified_at") or r["created_at"], r["created_at"]), reverse=True):
        out.setdefault(r[key], r)
    return out


async def generate_for_loan(db, actor: Actor, loan: dict) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    today: date = clock.now().date()
    txns = await repo.find("payment_transactions", {"loan_ref_reported": loan["loan_ref"]}, limit=500)
    ids = [t["id"] for t in txns]
    verifs = _latest(await repo.find("verification_records", {"txn_id": {"$in": ids}}, limit=5000)) if ids else {}
    recons = _latest(await repo.find("reconciliation_records", {"txn_id": {"$in": ids}}, limit=5000)) if ids else {}
    open_exc = await repo.find("exceptions", {"loan_id": loan["id"], "status": {"$in": ["OPEN", "ASSIGNED"]}}, limit=200)
    sources = {s["id"]: s for s in await repo.find("transaction_sources", limit=200)}
    case = await repo.find_one("recovery_cases", {"loan_id": loan["id"]})
    acts = await repo.find("recovery_activities", {"case_id": case["id"]}, sort=[("at", -1)], limit=200) if case else []
    promise = next((a for a in acts if a["type"] == "PROMISE_TO_PAY" and a.get("promised_date")), None)
    schedule = await repo.find("emi_schedule", {"loan_id": loan["id"]}, limit=200)
    overdue = sum(r["due_paise"] - r["paid_paise"] for r in schedule if r["status"] in ("OVERDUE", "PARTIAL"))
    last_contact = next((a["at"] for a in acts if a["type"] in ("CALL", "VISIT")), None)
    inputs = [{"txn_ref": t["txn_ref"], "verification": verifs[t["id"]]["status"] if t["id"] in verifs else None,
               "recon_status": recons[t["id"]]["status"] if t["id"] in recons else None, "ledger_entry_found": bool(recons[t["id"]]["ledger_entry_found"]) if t["id"] in recons else False} for t in txns]
    result = evaluate(loan, inputs, open_exc, date.fromisoformat(promise["promised_date"]) if promise else None, today)
    evidence = sorted({*(v["id"] for v in verifs.values()), *(r["id"] for r in recons.values()), *(e["id"] for e in open_exc), *ids})
    fingerprint = hashlib.sha256("|".join([result["action"], *sorted(result["reason_codes"]), *evidence]).encode()).hexdigest()[:20]
    latest = (await repo.find("recovery_recommendations", {"loan_id": loan["id"]}, sort=[("generated_at", -1)], limit=1) or [None])[0]
    if latest and (latest.get("details") or {}).get("fingerprint") == fingerprint:
        return {**latest, "unchanged": True}
    fresh = [sources[t["source_id"]]["last_sync_at"] for t in txns if t["source_id"] in sources and sources[t["source_id"]]["last_sync_at"]]
    days = (clock.now() - last_contact).days if last_contact else 30
    stamp = datetime.now(timezone.utc)
    details = {
        "fingerprint": fingerprint, "rule": result["rule"], "dpd": loan["dpd"], "dpd_bucket": loan["dpd_bucket"], "overdue_paise": overdue, "unresolved": result["unresolved"],
        "priority_score": priority_score(loan["dpd"], overdue, days) if result["action"] == "PROCEED" else None, "days_since_contact": days,
        "promise_date": promise["promised_date"] if promise else None, "approver_role": "MANAGER" if result["requires_approval"] else None,
        "source_records": [{"txn_ref": t["txn_ref"], "source_code": sources[t["source_id"]]["code"] if t["source_id"] in sources else None, "verification": i["verification"], "reconciliation": i["recon_status"]} for t, i in zip(txns, inputs)],
    }
    doc = RecoveryRecommendation(id=str(uuid.uuid4()), created_at=stamp, updated_at=stamp, organization_id=actor.organization_id, loan_id=loan["id"], action_enum=result["action"], reason_codes=result["reason_codes"],
                                 evidence_refs=evidence, rule_version=RULE_VERSION, data_fresh_as_of=min(fresh) if fresh else None, change_conditions=result["change_conditions"],
                                 requires_approval=result["requires_approval"], approved_by=None, generated_at=stamp, details=details).model_dump()
    await repo.insert("recovery_recommendations", doc)
    await log_event(db, actor, "RECOMMEND", "RECOMMEND", "recovery_recommendation", doc["id"], None,
                    {"loan_id": loan["id"], "action": doc["action_enum"], "rule": result["rule"], "reason_codes": doc["reason_codes"], "rule_version": RULE_VERSION, "requires_approval": doc["requires_approval"]})
    return {**doc, "unchanged": False}
