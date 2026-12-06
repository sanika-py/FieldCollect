import calendar
import uuid
from datetime import date, datetime, timedelta, timezone

from app.core.config import DEMO_NOW
from app.core.money import rupees_to_paise

NS = uuid.UUID("f1e1d0c0-0000-4000-8000-00000000fc01")
ORG_A, ORG_B = "A", "B"

PERMISSIONS = {
    "MANAGER": ["dashboard.read", "borrowers.read", "verification.run", "recommendations.approve", "exceptions.manage", "audit.read", "cases.manage"],
    "AGENT": ["borrowers.read_assigned", "verification.run", "activities.write", "escalation.request"],
    "ADMIN": ["users.manage", "exceptions.manage", "audit.read", "imports.manage", "config.manage", "seed.reset"],
}

USERS = [  # (org, key, email, full_name, role, password env var)
    (ORG_A, "manager", "manager@demo.fieldcollect", "Demo Manager A", "MANAGER", "SEED_PASSWORD_MANAGER"),
    (ORG_A, "agent", "agent@demo.fieldcollect", "Demo Agent A", "AGENT", "SEED_PASSWORD_AGENT"),
    (ORG_A, "admin", "admin@demo.fieldcollect", "Demo Admin A", "ADMIN", "SEED_PASSWORD_ADMIN"),
    (ORG_B, "manager", "manager.b@demo.fieldcollect", "Demo Manager B", "MANAGER", "SEED_PASSWORD_MANAGER"),
]

# (org, source key, code, name, type, hours since last sync)
SOURCES = [
    (ORG_A, "upi_a", "SRC-UPI-A", "Simulated UPI gateway A", "GATEWAY", 2),
    (ORG_A, "upi_b", "SRC-UPI-B", "Simulated UPI gateway B", "GATEWAY", 2),
    (ORG_A, "nach", "SRC-NACH", "Simulated NACH mandate feed", "NACH_FEED", 2),
    (ORG_A, "bank_stale", "SRC-BANK-STALE", "Simulated bank statement feed", "BANK_STATEMENT", 24 * 5),
    (ORG_B, "upi_b1", "SRC-UPI-B1", "Simulated UPI gateway (Lender B)", "GATEWAY", 2),
]

TENURE = 12
INTEREST_PERCENT = 15  # of each EMI, integer arithmetic only

# borrower scenarios: emi, first due date, fully paid instalments (lender ledger view), partial payment on the next one (rupees),
# agent assigned, source-reported balance adjustment in rupees
BORROWERS = [
    dict(org=ORG_A, ref="BRW-001", loan="LN-1001", name="Asha Verma", emi="8500", first_due=date(2026, 1, 23), paid=10, partial=None, agent=True, src_adj="-8500", tail="4101"),
    dict(org=ORG_A, ref="BRW-002", loan="LN-1002", name="Ravi Kulkarni", emi="12000", first_due=date(2026, 1, 25), paid=10, partial="11500", agent=True, src_adj="-500", tail="4102"),
    dict(org=ORG_A, ref="BRW-003", loan="LN-1003", name="Meera Iyer", emi="6200", first_due=date(2026, 1, 21), paid=9, partial=None, agent=True, src_adj="0", tail="4103"),
    dict(org=ORG_A, ref="BRW-004", loan="LN-1004", name="Sanjay Patil", emi="9000", first_due=date(2026, 1, 1), paid=11, partial=None, agent=False, src_adj="0", tail="4104"),
    dict(org=ORG_A, ref="BRW-005", loan="LN-1005", name="Neha Shah", emi="7400", first_due=date(2026, 1, 28), paid=11, partial=None, agent=False, src_adj="0", tail="4105"),
    dict(org=ORG_A, ref="BRW-006", loan="LN-1006", name="Imran Sheikh", emi="10000", first_due=date(2026, 1, 30), paid=11, partial=None, agent=False, src_adj="0", tail="4106"),
    dict(org=ORG_B, ref="BRW-B01", loan="LN-B101", name="Kavita Rao", emi="5000", first_due=date(2026, 1, 10), paid=10, partial=None, agent=False, src_adj="0", tail="4201"),
]


def at(day: str, hhmm: str = "09:00") -> datetime:
    return datetime.fromisoformat(f"{day}T{hhmm}:00+00:00")


# payments: (org, loan ref, source key, txn_ref, mode, amount rupees, source_status, txn_at, ledger posted_at or None, ledger amount rupees)
PAYMENTS = [
    (ORG_A, "LN-1001", "upi_a", "412345678901", "UPI", "8500", "SUCCESS", at("2026-12-02"), None, None),
    (ORG_A, "LN-1002", "upi_a", "523456789012", "UPI", "12000", "SUCCESS", at("2026-12-01"), at("2026-12-02", "07:00"), "11500"),
    (ORG_A, "LN-1003", "upi_a", "303456789001", "UPI", "6200", "SUCCESS", at("2026-09-21"), at("2026-09-21", "10:00"), "6200"),
    (ORG_A, "LN-1004", "nach", "NACH20261204004", "NACH", "9000", "PENDING", at("2026-12-04"), None, None),
    (ORG_A, "LN-1005", "upi_a", "634567890123", "UPI", "7400", "SUCCESS", at("2026-12-03"), at("2026-12-04", "06:00"), "7400"),
    (ORG_A, "LN-1005", "upi_b", "634567890123", "UPI", "7400", "SUCCESS", at("2026-12-03"), None, None),
    (ORG_A, "LN-1006", "bank_stale", "706789012345", "UPI", "10000", "SUCCESS", at("2026-11-30"), at("2026-11-30", "10:00"), "10000"),
    (ORG_B, "LN-B101", "upi_b1", "811122223333", "UPI", "5000", "SUCCESS", at("2026-10-10"), at("2026-10-10", "10:00"), "5000"),
]


def sid(*parts: str) -> str:
    return str(uuid.uuid5(NS, "|".join(parts)))


def org_id(org: str) -> str:
    return sid("org", org)


def add_months(d: date, months: int) -> date:
    index = d.month - 1 + months
    year, month = d.year + index // 12, index % 12 + 1
    return date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def dpd_bucket(dpd: int) -> str:
    if dpd <= 0:
        return "Current"
    if dpd <= 30:
        return "1-30"
    if dpd <= 60:
        return "31-60"
    return "61-90" if dpd <= 90 else "90+"


def build_schedule(spec: dict, today: date) -> list[dict]:
    emi = rupees_to_paise(spec["emi"])
    interest = emi * INTEREST_PERCENT // 100
    partial = rupees_to_paise(spec["partial"]) if spec["partial"] else 0
    rows = []
    for number in range(1, TENURE + 1):
        due = add_months(spec["first_due"], number - 1)
        paid = 0
        if number <= spec["paid"]:
            paid, status = emi, "PAID"
        elif number == spec["paid"] + 1 and partial:
            paid, status = partial, "PARTIAL"
        else:
            status = "OVERDUE" if due < today else "UPCOMING"
        rows.append(dict(instalment_no=number, due_date=due.isoformat(), principal_paise=emi - interest, interest_paise=interest, due_paise=emi, paid_paise=paid, status=status))
    return rows


def loan_position(spec: dict, rows: list[dict], today: date) -> dict:
    unpaid = [r for r in rows if r["paid_paise"] < r["due_paise"]]
    late = [r for r in unpaid if date.fromisoformat(r["due_date"]) < today]
    dpd = (today - date.fromisoformat(late[0]["due_date"])).days if late else 0
    balance = sum(r["due_paise"] - r["paid_paise"] for r in unpaid)
    return dict(dpd=dpd, dpd_bucket=dpd_bucket(dpd), ledger_balance_paise=balance, source_reported_balance_paise=balance + rupees_to_paise(spec["src_adj"]), principal_paise=sum(r["principal_paise"] for r in rows), emi_paise=rupees_to_paise(spec["emi"]))


def hours_before_now(hours: int) -> datetime:
    return DEMO_NOW - timedelta(hours=hours)


UTC = timezone.utc
