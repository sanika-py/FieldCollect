from typing import Literal

ROLE_NAMES = ("MANAGER", "AGENT", "ADMIN")
DPD_BUCKETS = ("Current", "1-30", "31-60", "61-90", "90+")

Role = Literal["MANAGER", "AGENT", "ADMIN"]
DpdBucket = Literal["Current", "1-30", "31-60", "61-90", "90+"]
LoanStatus = Literal["ACTIVE", "CLOSED"]
EmiStatus = Literal["PAID", "PARTIAL", "OVERDUE", "UPCOMING"]
SourceType = Literal["GATEWAY", "NACH_FEED", "BANK_STATEMENT"]
SourceStatus = Literal["ACTIVE", "DOWN", "DISABLED"]
ImportStatus = Literal["QUEUED", "RUNNING", "DONE", "FAILED"]
PaymentMode = Literal["UPI", "NACH", "IMPS", "NEFT", "CASH_AT_BRANCH"]
TxnSourceStatus = Literal["SUCCESS", "PENDING", "FAILED", "REVERSED"]
VerificationStatus = Literal[
    "VERIFIED", "PENDING_CONFIRMATION", "MISMATCH", "DUPLICATE", "FAILED", "STALE_DATA", "MANUAL_REVIEW", "UNVERIFIED"
]
ReconciliationStatus = Literal["MATCHED", "MISMATCH", "NOT_IN_LEDGER"]
Allocation = Literal["ALLOCATED", "UNKNOWN", "PROVISIONAL"]
ExceptionType = Literal[
    "PAYMENT_NOT_IN_LEDGER", "AMOUNT_DIFFERENCE", "DUPLICATE_REFERENCE", "STALE_SOURCE", "SOURCE_UNAVAILABLE", "ALLOCATION_UNKNOWN"
]
ExceptionStatus = Literal["OPEN", "ASSIGNED", "RESOLVED"]
CaseStatus = Literal["OPEN", "ESCALATED", "CLOSED"]
Priority = Literal["LOW", "MEDIUM", "HIGH"]
ActivityType = Literal["CALL", "VISIT", "NOTE", "PROMISE_TO_PAY", "ESCALATION_REQUEST"]
RecommendationAction = Literal[
    "PROCEED", "HOLD", "WAIT", "REVIEW", "INVESTIGATE", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE"
]

VERIFICATION_SEVERITY = ("FAILED", "DUPLICATE", "MISMATCH", "STALE_DATA", "UNVERIFIED", "PENDING_CONFIRMATION", "MANUAL_REVIEW", "VERIFIED")


def dpd_bucket(dpd: int) -> str:
    if dpd <= 0:
        return "Current"
    if dpd <= 30:
        return "1-30"
    if dpd <= 60:
        return "31-60"
    return "61-90" if dpd <= 90 else "90+"
