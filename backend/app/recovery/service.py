import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from pymongo.errors import DuplicateKeyError

from app.audit.logger import log_event
from app.core import clock
from app.core.errors import AppError
from app.core.money import rupees_to_paise
from app.core.repository import TenantRepo
from app.core.security import Actor
from app.models.entities import RecommendationDecision, RecoveryActivity, RecoveryCase
from app.recommendations.engine import generate_for_loan
from app.recommendations.rules import LABELS, OVERRIDABLE

CHECKLIST = [
    {"key": "contact_window", "label": "Contact only between 8:00 AM and 7:00 PM IST"},
    {"key": "identity", "label": "Confirm you are speaking to the borrower before sharing any account detail"},
    {"key": "respect", "label": "Use courteous language; no threats, harassment or pressure"},
    {"key": "third_party", "label": "Do not discuss the debt with family, neighbours or employers"},
    {"key": "record", "label": "Record every contact and any promise in this case straight after"},
    {"key": "no_auto_messages", "label": "No messages are sent by this system; contact is manual"},
]
ORDER = ["PROCEED", "REVIEW", "INVESTIGATE", "HOLD", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE", "WAIT"]
NOT_FOUND = AppError(404, "NOT_FOUND", "Record not found")


async def _scope_loans(repo: TenantRepo, actor: Actor, borrower_id: Optional[str] = None) -> list[dict]:
    flt: dict = {}
    if actor.role == "AGENT":
        flt["assigned_agent_id"] = actor.user_id
    if borrower_id:
        flt["id"] = borrower_id
    borrowers = {b["id"]: b for b in await repo.find("borrowers", flt, limit=500)}
    loans = await repo.find("loan_accounts", {"borrower_id": {"$in": list(borrowers)}}, limit=500) if borrowers else []
    for l in loans:
        l["_borrower"] = borrowers[l["borrower_id"]]
    return loans


def approval_state(rec: dict, decision: Optional[dict]) -> str:
    if decision:
        return decision["decision"]
    return "PENDING" if rec["requires_approval"] else "NOT_REQUIRED"


def _present(rec: dict, loan: dict, decision: Optional[dict], case: Optional[dict]) -> dict:
    d, b = rec.get("details") or {}, loan["_borrower"]
    state = approval_state(rec, decision)
    overridden = state == "OVERRIDDEN"
    allowed = not overridden and ((rec["action_enum"] == "PROCEED" and state in ("NOT_REQUIRED", "APPROVED")) or (rec["action_enum"] == "HOLD" and state == "APPROVED"))
    return {
        "id": rec["id"], "loan_id": loan["id"], "loan_ref": loan["loan_ref"], "borrower_id": b["id"], "borrower_ref": b["borrower_ref"], "borrower_name": b["full_name"],
        "action": rec["action_enum"], "label": "Promise to pay pending" if "PROMISE_PENDING" in rec["reason_codes"] and not overridden else LABELS[decision["override_action"] if overridden else rec["action_enum"]], "effective_action": decision["override_action"] if overridden else rec["action_enum"],
        "reason_codes": rec["reason_codes"], "evidence_refs": rec["evidence_refs"], "source_records": d.get("source_records", []), "unresolved": d.get("unresolved", []),
        "data_fresh_as_of": rec["data_fresh_as_of"], "rule_version": rec["rule_version"], "rule": d.get("rule"), "change_conditions": rec["change_conditions"],
        "requires_approval": rec["requires_approval"], "approval_state": state, "decision": decision, "contact_allowed": allowed, "priority_score": d.get("priority_score"),
        "dpd": d.get("dpd"), "dpd_bucket": d.get("dpd_bucket"), "overdue_paise": d.get("overdue_paise"), "promise_date": d.get("promise_date"),
        "generated_at": rec["generated_at"], "case_id": case["id"] if case else None,
    }


async def _latest(repo: TenantRepo, loan_id: str) -> tuple[Optional[dict], Optional[dict]]:
    rec = (await repo.find("recovery_recommendations", {"loan_id": loan_id}, sort=[("generated_at", -1)], limit=1) or [None])[0]
    dec = (await repo.find("recommendation_decisions", {"recommendation_id": rec["id"]}, sort=[("at", -1)], limit=1) or [None])[0] if rec else None
    return rec, dec


async def run_recommendations(db, actor: Actor, borrower_id: Optional[str]) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    loans = await _scope_loans(repo, actor, borrower_id)
    if borrower_id and not loans:
        raise NOT_FOUND
    results = [await generate_for_loan(db, actor, l) for l in loans]
    return {"processed": len(results), "new": sum(1 for r in results if not r["unchanged"]), "unchanged": sum(1 for r in results if r["unchanged"])}


async def list_recommendations(db, actor: Actor, action: Optional[str], borrower_id: Optional[str] = None) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    items = []
    for loan in await _scope_loans(repo, actor, borrower_id):
        rec, dec = await _latest(repo, loan["id"])
        if rec and (not action or rec["action_enum"] == action):
            case = await repo.find_one("recovery_cases", {"loan_id": loan["id"]})
            items.append(_present(rec, loan, dec, case))
    items.sort(key=lambda i: (ORDER.index(i["effective_action"]), -(i["priority_score"] or 0), i["borrower_ref"]))
    return {"items": items, "total": len(items)}


async def _manager_rec(repo: TenantRepo, actor: Actor, rec_id: str) -> tuple[dict, dict]:
    rec = await repo.find_one("recovery_recommendations", {"id": rec_id})
    if not rec:
        raise NOT_FOUND
    latest, _ = await _latest(repo, rec["loan_id"])
    if latest["id"] != rec["id"]:
        raise AppError(409, "STALE_RECOMMENDATION", "A newer recommendation exists for this loan")
    return rec, (await repo.find_one("recommendation_decisions", {"recommendation_id": rec_id}) or {})


async def decide(db, actor: Actor, rec_id: str, decision: str, reason: str, override_action: Optional[str] = None) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    rec, existing = await _manager_rec(repo, actor, rec_id)
    if existing:
        raise AppError(409, "ALREADY_DECIDED", "This recommendation already has a decision")
    if decision == "OVERRIDDEN":
        if rec["action_enum"] not in OVERRIDABLE:
            raise AppError(409, "NOT_OVERRIDABLE", "Only rule 1 to 4 outcomes can be overridden")
        if override_action not in ("WAIT", "HOLD", "REVIEW", "INVESTIGATE", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE") or override_action == rec["action_enum"]:
            raise AppError(422, "INVALID_OVERRIDE", "Override must choose a different, non-PROCEED action")
    elif not rec["requires_approval"]:
        raise AppError(409, "APPROVAL_NOT_REQUIRED", "This recommendation does not need approval")
    now = datetime.now(timezone.utc)
    doc = RecommendationDecision(id=str(uuid.uuid4()), created_at=now, updated_at=now, organization_id=actor.organization_id, recommendation_id=rec_id, loan_id=rec["loan_id"],
                                 decision=decision, reason=reason, override_action=override_action, by=actor.user_id, at=now).model_dump()
    try:
        await repo.insert("recommendation_decisions", doc)
    except DuplicateKeyError:
        raise AppError(409, "ALREADY_DECIDED", "This recommendation already has a decision")
    await log_event(db, actor, "ACT", f"RECOMMENDATION_{decision}", "recovery_recommendation", rec_id, {"action": rec["action_enum"], "approval_state": "PENDING" if rec["requires_approval"] else "NOT_REQUIRED"},
                    {"decision": decision, "reason": reason, "override_action": override_action, "rule_version": rec["rule_version"]})
    return {"recommendation_id": rec_id, "decision": decision, "override_action": override_action, "by": actor.user_id}


async def _case(repo: TenantRepo, actor: Actor, case_id: str) -> dict:
    case = await repo.find_one("recovery_cases", {"id": case_id})
    if not case or (actor.role == "AGENT" and case["agent_id"] != actor.user_id):
        raise NOT_FOUND
    return case


async def _next_at(repo: TenantRepo, case_id: str) -> datetime:
    return clock.now() + timedelta(milliseconds=await repo.count("recovery_activities", {"case_id": case_id}))


async def _case_row(repo: TenantRepo, case: dict) -> dict:
    loan = await repo.find_one("loan_accounts", {"id": case["loan_id"]})
    b = await repo.find_one("borrowers", {"id": loan["borrower_id"]})
    agent = await repo.find_one("users", {"id": case["agent_id"]}, {"_id": 0, "full_name": 1})
    rec, dec = await _latest(repo, loan["id"])
    loan["_borrower"] = b
    return {**{k: case[k] for k in ("id", "loan_id", "agent_id", "status", "priority", "next_follow_up_at")}, "loan_ref": loan["loan_ref"], "borrower_id": b["id"], "borrower_ref": b["borrower_ref"],
            "borrower_name": b["full_name"], "agent_name": agent["full_name"] if agent else None, "dpd": loan["dpd"], "recommendation": _present(rec, loan, dec, case) if rec else None}


async def list_cases(db, actor: Actor, status: Optional[str]) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    flt: dict = {"agent_id": actor.user_id} if actor.role == "AGENT" else {}
    if status:
        flt["status"] = status
    cases = await repo.find("recovery_cases", flt, sort=[("next_follow_up_at", 1), ("id", 1)], limit=200)
    return {"items": [await _case_row(repo, c) for c in cases]}


async def get_case(db, actor: Actor, case_id: str) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    case = await _case(repo, actor, case_id)
    acts = await repo.find("recovery_activities", {"case_id": case_id}, sort=[("at", -1)], limit=200)
    return {**await _case_row(repo, case), "activities": acts, "checklist": CHECKLIST}


async def create_case(db, actor: Actor, loan_id: str, agent_id: Optional[str], priority: str, follow_up: Optional[datetime]) -> dict:
    _not_past(follow_up)
    repo = TenantRepo(db, actor.organization_id)
    loan = await repo.find_one("loan_accounts", {"id": loan_id})
    if not loan:
        raise NOT_FOUND
    if await repo.find_one("recovery_cases", {"loan_id": loan_id}):
        raise AppError(409, "CASE_EXISTS", "A case already exists for this loan")
    borrower = await repo.find_one("borrowers", {"id": loan["borrower_id"]})
    agent_id = agent_id or borrower.get("assigned_agent_id")
    if not agent_id or not await repo.find_one("users", {"id": agent_id, "role": "AGENT", "active": True}):
        raise AppError(422, "INVALID_AGENT", "Choose an active agent in your organisation")
    now = datetime.now(timezone.utc)
    doc = RecoveryCase(id=str(uuid.uuid4()), created_at=now, updated_at=now, organization_id=actor.organization_id, loan_id=loan_id, agent_id=agent_id, status="OPEN", priority=priority, next_follow_up_at=follow_up).model_dump()
    await repo.insert("recovery_cases", doc)
    await repo.update_one("borrowers", {"id": borrower["id"]}, {"assigned_agent_id": agent_id})
    await log_event(db, actor, "ACT", "CASE_CREATED", "recovery_case", doc["id"], None, {"loan_id": loan_id, "agent_id": agent_id, "priority": priority})
    return await get_case(db, actor, doc["id"])


def _not_past(when: Optional[datetime]) -> None:
    if when is not None and (when if when.tzinfo else when.replace(tzinfo=timezone.utc)) < clock.now():
        raise AppError(422, "FOLLOW_UP_IN_PAST", "Choose a follow-up date and time that is not in the past")


async def update_case(db, actor: Actor, case_id: str, event: str, fields: dict) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    case = await _case(repo, actor, case_id)
    if event == "CASE_FOLLOW_UP_SET":
        _not_past(fields["next_follow_up_at"])
    if event == "CASE_ASSIGNED":
        if not await repo.find_one("users", {"id": fields["agent_id"], "role": "AGENT", "active": True}):
            raise AppError(422, "INVALID_AGENT", "Choose an active agent in your organisation")
        loan = await repo.find_one("loan_accounts", {"id": case["loan_id"]})
        await repo.update_one("borrowers", {"id": loan["borrower_id"]}, {"assigned_agent_id": fields["agent_id"]})
    if event == "CASE_ESCALATED":
        if case["status"] == "ESCALATED":
            raise AppError(409, "ALREADY_ESCALATED", "This case is already escalated")
        stamp = datetime.now(timezone.utc)
        await repo.insert("recovery_activities", RecoveryActivity(id=str(uuid.uuid4()), created_at=stamp, updated_at=stamp, organization_id=actor.organization_id, case_id=case_id,
                          type="ESCALATION_REQUEST", outcome="ESCALATED", note=fields.pop("reason"), promised_amount_paise=None, promised_date=None, at=await _next_at(repo, case_id), by=actor.user_id).model_dump())
        fields = {"status": "ESCALATED"}
    await repo.update_one("recovery_cases", {"id": case_id}, fields)
    await log_event(db, actor, "ACT", event, "recovery_case", case_id, {k: case.get(k) for k in fields}, fields)
    return await get_case(db, actor, case_id)


async def add_activity(db, actor: Actor, case_id: str, type_: str, outcome: str, note: str, amount: Optional[str], promised_date: Optional[str]) -> dict:
    repo = TenantRepo(db, actor.organization_id)
    case = await _case(repo, actor, case_id)
    loan = await repo.find_one("loan_accounts", {"id": case["loan_id"]})
    loan["_borrower"] = await repo.find_one("borrowers", {"id": loan["borrower_id"]})
    paise = None
    if type_ == "PROMISE_TO_PAY":
        try:
            paise = rupees_to_paise(amount or "")
            pd = date.fromisoformat(promised_date or "")
        except (ValueError, TypeError):
            raise AppError(422, "INVALID_PROMISE", "A promise needs a valid amount and date")
        if paise <= 0 or pd < clock.now().date():
            raise AppError(422, "INVALID_PROMISE", "The promised amount must be positive and the date cannot be in the past")
    if type_ in ("CALL", "VISIT"):
        await generate_for_loan(db, actor, loan)
        rec, dec = await _latest(repo, loan["id"])
        if not rec or not _present(rec, loan, dec, case)["contact_allowed"]:
            await log_event(db, actor, "ACT", "CONTACT_BLOCKED", "recovery_case", case_id, None, {"type": type_, "action": rec["action_enum"] if rec else None})
            raise AppError(409, "RECOVERY_NOT_ALLOWED", "Contact is not allowed: the latest recommendation is not an approved PROCEED or released HOLD")
    now = datetime.now(timezone.utc)
    doc = RecoveryActivity(id=str(uuid.uuid4()), created_at=now, updated_at=now, organization_id=actor.organization_id, case_id=case_id, type=type_, outcome=outcome, note=note,
                           promised_amount_paise=paise, promised_date=promised_date if paise else None, at=await _next_at(repo, case_id), by=actor.user_id).model_dump()
    await repo.insert("recovery_activities", doc)
    await log_event(db, actor, "ACT", f"ACTIVITY_{type_}", "recovery_activity", doc["id"], None, {"case_id": case_id, "outcome": outcome, "promised_amount_paise": paise, "promised_date": doc["promised_date"]})
    if type_ == "PROMISE_TO_PAY":
        await generate_for_loan(db, actor, loan)
    return doc
