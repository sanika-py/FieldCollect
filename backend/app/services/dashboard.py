from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.core import clock
from app.core.repository import TenantRepo
from app.core.security import Actor

ATTENTION = ("HOLD", "REVIEW", "INVESTIGATE", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE")
BLOCKED_STATUSES = ("FAILED", "DUPLICATE", "MISMATCH", "STALE_DATA", "UNVERIFIED", "MANUAL_REVIEW")


def _month_start(d: datetime) -> datetime:
    return d.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _latest_by(rows: list[dict], key: str, stamp: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in sorted(rows, key=lambda r: (r.get(stamp) or r["created_at"], r["created_at"]), reverse=True):
        out.setdefault(r[key], r)
    return out


def _period(txns: list[dict], status: dict[str, str], start: datetime, end: datetime) -> int:
    return sum(1 for t in txns if start <= t["txn_at"] < end and status.get(t["id"]) == "VERIFIED")


def _weeks(txns: list[dict], status: dict[str, str], now: datetime) -> list[dict]:
    if not txns:
        return []
    monday = lambda d: (d - timedelta(days=d.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)  # noqa: E731
    first, last = monday(min(t["txn_at"] for t in txns)), monday(now)
    first = max(first, last - timedelta(weeks=11))
    rows = {first + timedelta(weeks=n): {"verified_paise": 0, "pending_paise": 0, "attention_paise": 0, "verified_count": 0} for n in range(int((last - first).days // 7) + 1)}
    for t in txns:
        row = rows.get(monday(t["txn_at"]))
        if row is None:
            continue
        s = status.get(t["id"])
        if s == "VERIFIED":
            row["verified_paise"] += t["amount_paise"]
            row["verified_count"] += 1
        elif s == "PENDING_CONFIRMATION":
            row["pending_paise"] += t["amount_paise"]
        else:
            row["attention_paise"] += t["amount_paise"]
    return [{"week_start": k.date().isoformat(), **v} for k, v in sorted(rows.items())]


async def summary(db, actor: Actor) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    now = clock.now()
    borrowers = await repo.find("borrowers", limit=1000, projection={"_id": 0, "id": 1, "borrower_ref": 1, "full_name": 1})
    loans = await repo.find("loan_accounts", limit=1000)
    txns = await repo.find("payment_transactions", limit=5000)
    verifs = _latest_by(await repo.find("verification_records", limit=10000), "txn_id", "verified_at")
    status = {tid: v["status"] for tid, v in verifs.items()}
    exceptions = await repo.find("exceptions", {"status": {"$in": ["OPEN", "ASSIGNED"]}}, limit=1000)
    cases = await repo.find("recovery_cases", limit=1000)
    recs = _latest_by(await repo.find("recovery_recommendations", limit=5000), "loan_id", "generated_at")
    by_b = {b["id"]: b for b in borrowers}
    by_t = {t["id"]: t for t in txns}
    this_start = _month_start(now)
    prior_start = _month_start(this_start - timedelta(days=1))
    current, prior = _period(txns, status, this_start, this_start + timedelta(days=32)), _period(txns, status, prior_start, this_start)
    weeks = _weeks(txns, status, now)
    pct = int((Decimal(current - prior) * 100 / Decimal(prior)).quantize(Decimal(1), rounding=ROUND_HALF_UP)) if prior > 0 else None
    actions = Counter(r["action_enum"] for r in recs.values())
    attention = []
    for l in loans:
        r = recs.get(l["id"])
        if r and r["action_enum"] in ATTENTION and l["borrower_id"] in by_b:
            b = by_b[l["borrower_id"]]
            attention.append({"borrower_id": b["id"], "borrower_ref": b["borrower_ref"], "borrower_name": b["full_name"], "loan_ref": l["loan_ref"], "action": r["action_enum"], "reason_code": (r["reason_codes"] or [None])[0], "dpd": l["dpd"]})
    attention.sort(key=lambda a: (ATTENTION.index(a["action"]), -a["dpd"], a["borrower_ref"]))
    recent = []
    for v in sorted(verifs.values(), key=lambda v: v["verified_at"], reverse=True)[:6]:
        t = by_t.get(v["txn_id"])
        loan = next((l for l in loans if t and l["loan_ref"] == t["loan_ref_reported"]), None)
        b = by_b.get(loan["borrower_id"]) if loan else None
        recent.append({"txn_id": v["txn_id"], "txn_ref": t["txn_ref"] if t else None, "amount_paise": t["amount_paise"] if t else None, "status": v["status"], "verified_at": v["verified_at"], "borrower_id": b["id"] if b else None, "borrower_name": b["full_name"] if b else None, "borrower_ref": b["borrower_ref"] if b else None})
    return {
        "as_of": now, "is_simulated": True, "total_accounts": len(loans), "total_borrowers": len(borrowers), "active_loan_accounts": sum(1 for l in loans if l["status"] == "ACTIVE"),
        "outstanding_lender_confirmed_paise": sum(l["ledger_balance_paise"] for l in loans),
        "payments": {"total": len(txns), "verified": sum(1 for s in status.values() if s == "VERIFIED"), "pending_confirmation": sum(1 for s in status.values() if s == "PENDING_CONFIRMATION"),
                     "needs_attention": sum(1 for s in status.values() if s in BLOCKED_STATUSES), "not_verified_yet": len(txns) - len(status)},
        "kpis": {
            "verified_this_month": {"value": current, "prior_value": prior if prior > 0 else None, "percent_change": pct, "series": [w["verified_count"] for w in weeks] if len(weeks) >= 2 else None},
            "open_exceptions": {"value": len(exceptions), "prior_value": None, "percent_change": None, "series": None},
            "actions_on_hold": {"value": actions.get("HOLD", 0), "prior_value": None, "percent_change": None, "series": None},
        },
        "exceptions": {"open": len(exceptions), "by_type": dict(Counter(e["exception_type"] for e in exceptions))},
        "accounts_needing_attention": {"count": len(attention), "items": attention[:6]}, "recent_verifications": recent, "volume_series": weeks,
        "dpd_buckets": dict(Counter(l["dpd_bucket"] for l in loans)),
        "recovery": {"recommendations_by_action": dict(actions), "eligible_for_follow_up": actions.get("PROCEED", 0), "not_assessed": len(loans) - len(recs),
                     "cases_assigned": sum(1 for c in cases if c["status"] != "CLOSED"), "cases_escalated": sum(1 for c in cases if c["status"] == "ESCALATED")},
    }


async def audit_list(db, actor: Actor, event_type: Optional[str], entity_type: Optional[str], actor_id: Optional[str], date_from: Optional[datetime], date_to: Optional[datetime], skip: int, limit: int) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    flt: dict = {}
    if event_type:
        flt["event_type"] = event_type
    if entity_type:
        flt["entity_type"] = entity_type
    names = {u["id"]: u["full_name"] for u in await repo.find("users", limit=200, projection={"_id": 0, "id": 1, "full_name": 1})}
    if actor_id:
        flt["actor.user_id"] = actor_id if actor_id in names else {"$nin": list(names)}
    if date_from or date_to:
        flt["at"] = {**({"$gte": date_from} if date_from else {}), **({"$lt": date_to} if date_to else {})}
    total = await repo.count("audit_logs", flt)
    rows = await repo.find("audit_logs", flt, sort=[("at", -1), ("id", 1)], skip=skip, limit=limit)
    def clean(r: dict) -> dict:
        uid, own = r["actor"].get("user_id"), r["actor"].get("user_id") in names
        after = {k: v for k, v in (r.get("after") or {}).items() if k != "requested_from_organization" or v == actor.organization_id} if r.get("after") else r.get("after")
        who = (uid, names[uid], r["actor"].get("role")) if own else ("system", "System", "SYSTEM")
        return {"id": r["id"], "at": r["at"], "event_type": r["event_type"], "stage": r["stage"], "entity_type": r["entity_type"], "entity_id": r["entity_id"], "actor_id": who[0], "actor_name": who[1], "actor_role": who[2], "before": r.get("before"), "after": after}

    items = [clean(r) for r in rows]
    return {"items": items, "total": total, "skip": skip, "limit": limit}


async def audit_filters(db, actor: Actor) -> dict:
    org = {"organization_id": actor.organization_id}
    events = sorted(await db.audit_logs.distinct("event_type", org))
    entities = sorted(await db.audit_logs.distinct("entity_type", org))
    users = await TenantRepo(db, actor.organization_id).find("users", limit=200, projection={"_id": 0, "id": 1, "full_name": 1, "role": 1})
    return {"event_types": events, "entity_types": entities, "actors": sorted(users, key=lambda u: u["full_name"])}
