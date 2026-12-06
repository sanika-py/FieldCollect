from typing import Optional

from app.core import clock
from app.core.repository import TenantRepo
from app.core.security import Actor

LOAN_FIELDS = ("id", "loan_ref", "borrower_id", "principal_paise", "emi_paise", "status", "dpd", "dpd_bucket", "ledger_synced_at")
SCHEDULE_FIELDS = ("instalment_no", "due_date", "due_paise", "paid_paise", "principal_paise", "interest_paise", "status")


def present_loan(loan: dict, rows: list[dict]) -> dict:
    today = clock.now().date().isoformat()
    lender = loan["ledger_balance_paise"]
    source = loan["source_reported_balance_paise"]
    overdue = sum(r["due_paise"] - r["paid_paise"] for r in rows if r["paid_paise"] < r["due_paise"] and r["due_date"] < today)
    return {
        **{k: loan[k] for k in LOAN_FIELDS},
        "lender_confirmed_balance_paise": lender,
        "source_reported_balance_paise": source,
        "balance_difference_paise": source - lender,
        "provisional": source != lender,
        "overdue_paise": overdue,
        "schedule": [{k: r[k] for k in SCHEDULE_FIELDS} for r in sorted(rows, key=lambda r: r["instalment_no"])],
        "source": "simulated",
    }


async def get_loan(db, actor: Actor, loan_id: str) -> Optional[dict]:
    repo = TenantRepo(db, actor.organization_id)
    loan = await repo.find_one("loan_accounts", {"id": loan_id})
    if not loan:
        return None
    scope = {"id": loan["borrower_id"], **({"assigned_agent_id": actor.user_id} if actor.role == "AGENT" else {})}
    if not await repo.find_one("borrowers", scope):
        return None
    rows = await repo.find("emi_schedule", {"loan_id": loan_id}, limit=100)
    return present_loan(loan, rows)
