from app.models.enums import VERIFICATION_SEVERITY


def overall_status(txn_ids: list[str], latest_status: dict[str, str]) -> dict:
    """Borrower-level status from the latest result of every payment. A payment with no result counts as UNVERIFIED.
    The highest-precedence status wins (FAILED > DUPLICATE > MISMATCH > STALE_DATA > UNVERIFIED > PENDING_CONFIRMATION > MANUAL_REVIEW > VERIFIED),
    so VERIFIED is returned only when there is at least one payment and every payment's latest result is VERIFIED."""
    if not txn_ids:
        return {"status": "UNVERIFIED", "total": 0, "with_result": 0, "never_run": 0, "reason": "NO_PAYMENTS"}
    statuses = [latest_status.get(t, "UNVERIFIED") for t in txn_ids]
    never_run = sum(1 for t in txn_ids if t not in latest_status)
    status = min(statuses, key=VERIFICATION_SEVERITY.index)
    reason = "PAYMENTS_NOT_VERIFIED" if never_run and status == "UNVERIFIED" else None
    return {"status": status, "total": len(txn_ids), "with_result": len(txn_ids) - never_run, "never_run": never_run, "reason": reason}
