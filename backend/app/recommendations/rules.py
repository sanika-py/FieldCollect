from datetime import date
from typing import Optional

RULE_VERSION = "rec-v1"
LABELS = {
    "PROCEED": "Eligible for authorised follow-up", "HOLD": "Hold affected recovery action", "WAIT": "Pending confirmation", "REVIEW": "Manual review",
    "INVESTIGATE": "Investigate", "REFRESH_DATA": "Refresh data", "INSUFFICIENT_EVIDENCE": "Insufficient evidence",
}
OVERRIDABLE = ("INVESTIGATE", "REVIEW", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE")  # outcomes of rules 1 to 4
BLOCKING_FOR_CONTACT = ("INVESTIGATE", "REVIEW", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE", "WAIT", "HOLD")


def evaluate(loan: dict, txns: list[dict], open_exceptions: list[dict], promise_date: Optional[date], today: date) -> dict:
    """Pure rule table, first match wins. txns: [{txn_ref, verification: status or None, recon_status, ledger_entry_found}]."""
    v = lambda *names: [t["txn_ref"] for t in txns if t["verification"] in names]  # noqa: E731
    exc = lambda *types: [e["exception_type"] for e in open_exceptions if e["exception_type"] in types]  # noqa: E731
    unresolved = [f"{e['exception_type']} ({e['id'][:8]})" for e in open_exceptions]
    out = lambda action, rule, reasons, change, approval=False: {  # noqa: E731
        "action": action, "rule": rule, "reason_codes": reasons, "change_conditions": change, "requires_approval": approval, "unresolved": unresolved}
    if v("FAILED", "DUPLICATE") or exc("DUPLICATE_REFERENCE"):
        codes = (["PAYMENT_FAILED"] if v("FAILED") else []) + (["PAYMENT_DUPLICATE"] if v("DUPLICATE") or exc("DUPLICATE_REFERENCE") else [])
        return out("INVESTIGATE", 1, codes, ["A manager resolves the failed or duplicate payment and verification is run again"], True)
    if v("MISMATCH", "MANUAL_REVIEW") or exc("AMOUNT_DIFFERENCE"):
        return out("REVIEW", 2, ["AMOUNT_MISMATCH" if exc("AMOUNT_DIFFERENCE") else "VERIFICATION_NEEDS_REVIEW"], ["The amount difference is resolved with evidence and reconciliation is run again"], True)
    if v("STALE_DATA"):
        return out("REFRESH_DATA", 3, ["SOURCE_STALE"], ["The payment source is synced again and verification is run again"])
    if v("UNVERIFIED") or any(t["verification"] is None for t in txns) or not loan.get("loan_ref") or loan.get("ledger_synced_at") is None:
        codes = (["PAYMENT_NOT_VERIFIED"] if v("UNVERIFIED") or any(t["verification"] is None for t in txns) else []) + (["ACCOUNT_DATA_INCOMPLETE"] if not loan.get("loan_ref") or loan.get("ledger_synced_at") is None else [])
        return out("INSUFFICIENT_EVIDENCE", 4, codes, ["Every payment is verified and the loan has a loan reference and a ledger sync time"])
    if v("PENDING_CONFIRMATION"):
        return out("WAIT", 5, ["PAYMENT_PENDING_CONFIRMATION"], ["The source confirms or fails the pending payment and verification is run again"])
    not_run = [t for t in txns if t["recon_status"] is None]
    missing = [t for t in txns if t["recon_status"] is not None and not t["ledger_entry_found"]]
    if not_run or missing or open_exceptions:
        codes = (["RECONCILIATION_NOT_RUN"] if not_run else []) + (["PAYMENT_NOT_IN_LEDGER"] if missing else []) + (["OPEN_EXCEPTION"] if open_exceptions else [])
        return out("HOLD", 6, codes, ["Reconciliation is run and every exception is resolved; a manager releases the hold"], True)
    if promise_date and promise_date >= today:
        return out("WAIT", 7, ["PROMISE_PENDING"], [f"The promised date {promise_date.isoformat()} passes without payment"])
    if loan["dpd"] > 0:
        return out("PROCEED", 8, ["ALL_PAYMENTS_VERIFIED", "LEDGER_AGREES", "OVERDUE"], ["Any new discrepancy, pending payment or stale source blocks this"], loan["dpd"] >= 90)
    return out("WAIT", 9, ["ACCOUNT_CURRENT"], ["The account becomes overdue"])


def priority_score(dpd: int, overdue_paise: int, days_since_contact: int) -> int:
    bucket = 40 if dpd > 90 else 30 if dpd > 60 else 20 if dpd > 30 else 10
    return bucket + min(overdue_paise // 1_000_000, 30) + min(days_since_contact, 30)
