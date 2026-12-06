from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, StrictBool, StrictInt

from app.models import enums as e


class Doc(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    created_at: datetime
    updated_at: datetime


class OrgDoc(Doc):
    organization_id: str


class Organization(Doc):
    code: str
    name: str
    status: str
    config: dict[str, Any]


class Role(Doc):
    name: e.Role
    permissions: list[str]


class User(OrgDoc):
    email: str
    full_name: str
    password_hash: str
    role_id: str
    role: e.Role
    active: StrictBool


class Borrower(OrgDoc):
    borrower_ref: str
    full_name: str
    phone_masked: str
    pan_masked: str
    aadhaar_masked: str
    assigned_agent_id: Optional[str]
    is_synthetic: StrictBool


class LoanAccount(OrgDoc):
    loan_ref: str
    borrower_id: str
    principal_paise: StrictInt
    emi_paise: StrictInt
    ledger_balance_paise: StrictInt
    source_reported_balance_paise: StrictInt
    ledger_synced_at: Optional[datetime]
    status: e.LoanStatus
    dpd: StrictInt
    dpd_bucket: e.DpdBucket


class EmiSchedule(OrgDoc):
    loan_id: str
    instalment_no: StrictInt
    due_date: str
    principal_paise: StrictInt
    interest_paise: StrictInt
    due_paise: StrictInt
    paid_paise: StrictInt
    status: e.EmiStatus


class TransactionSource(OrgDoc):
    code: str
    name: str
    type: e.SourceType
    is_simulated: StrictBool
    last_sync_at: Optional[datetime]
    status: e.SourceStatus


class ImportJob(OrgDoc):
    source_id: str
    file_ref: str
    idempotency_key: str
    status: e.ImportStatus
    records_total: StrictInt
    records_inserted: StrictInt
    records_duplicate: StrictInt
    records_rejected: StrictInt
    rejected_report: list[dict[str, Any]]
    file_sha256: Optional[str] = None
    started_at: Optional[datetime]
    finished_at: Optional[datetime]


class PaymentTransaction(OrgDoc):
    txn_ref: str
    source_id: str
    import_job_id: str
    loan_ref_reported: str
    borrower_ref_reported: str
    amount_paise: StrictInt
    mode: e.PaymentMode
    source_status: e.TxnSourceStatus
    txn_at: datetime
    ingested_at: datetime
    raw_payload: dict[str, Any]


class LedgerEntry(OrgDoc):
    loan_id: str
    ledger_ref: str
    utr: str
    amount_paise: StrictInt
    posted_at: datetime
    is_simulated: StrictBool


class VerificationRecord(OrgDoc):
    txn_id: str
    status: e.VerificationStatus
    checks: list[dict[str, Any]]
    failed_checks: list[str]
    evidence_refs: list[str]
    explanation: str
    verified_at: datetime
    rule_version: str


class ReconciliationRecord(OrgDoc):
    txn_id: str
    loan_id: str
    ledger_entry_found: StrictBool
    ledger_amount_paise: Optional[StrictInt]
    diff_paise: StrictInt
    allocation: e.Allocation
    status: e.ReconciliationStatus
    notes: str
    match_type: Optional[str] = None
    match_confidence: Optional[str] = None
    ledger_entry_id: Optional[str] = None
    source_amount_paise: Optional[StrictInt] = None
    details: Optional[dict[str, Any]] = None


class ExceptionRecord(OrgDoc):
    loan_id: str
    txn_id: str
    reconciliation_id: Optional[str]
    exception_type: e.ExceptionType
    status: e.ExceptionStatus
    assigned_to: Optional[str]
    resolution_note: Optional[str]
    evidence_refs: list[str]
    resolved_by: Optional[str]
    resolved_at: Optional[datetime]
    fingerprint: Optional[str] = None
    details: Optional[dict[str, Any]] = None


class RecoveryCase(OrgDoc):
    loan_id: str
    agent_id: str
    status: e.CaseStatus
    priority: e.Priority
    next_follow_up_at: Optional[datetime]


class RecoveryRecommendation(OrgDoc):
    loan_id: str
    action_enum: e.RecommendationAction
    reason_codes: list[str]
    evidence_refs: list[str]
    rule_version: str
    data_fresh_as_of: Optional[datetime]
    change_conditions: list[str]
    requires_approval: StrictBool
    approved_by: Optional[str]
    generated_at: datetime
    details: Optional[dict[str, Any]] = None


class RecoveryActivity(OrgDoc):
    case_id: str
    type: e.ActivityType
    outcome: str
    note: str
    promised_amount_paise: Optional[StrictInt]
    promised_date: Optional[str]
    at: datetime
    by: str


class RecommendationDecision(OrgDoc):
    recommendation_id: str
    loan_id: str
    decision: Literal["APPROVED", "REJECTED", "OVERRIDDEN"]
    reason: str
    override_action: Optional[e.RecommendationAction] = None
    by: str
    at: datetime


class AuditLog(OrgDoc):
    actor: dict[str, str]
    event_type: str
    entity_type: str
    entity_id: str
    stage: str
    before: Optional[dict[str, Any]]
    after: Optional[dict[str, Any]]
    at: datetime


MODELS = {
    "organizations": Organization,
    "roles": Role,
    "users": User,
    "borrowers": Borrower,
    "loan_accounts": LoanAccount,
    "emi_schedule": EmiSchedule,
    "transaction_sources": TransactionSource,
    "import_jobs": ImportJob,
    "payment_transactions": PaymentTransaction,
    "ledger_entries": LedgerEntry,
    "verification_records": VerificationRecord,
    "reconciliation_records": ReconciliationRecord,
    "exceptions": ExceptionRecord,
    "recovery_cases": RecoveryCase,
    "recovery_recommendations": RecoveryRecommendation,
    "recovery_activities": RecoveryActivity,
    "audit_logs": AuditLog,
}
TENANT_FREE = ("organizations", "roles")
