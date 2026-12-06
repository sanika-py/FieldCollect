from pymongo import ASCENDING, IndexModel

ORG = ("organization_id", ASCENDING)
_OPEN = {"status": {"$in": ["OPEN", "ASSIGNED"]}}


def _ix(*keys, unique=False, name=None, partial=None):
    spec = [(k, ASCENDING) if isinstance(k, str) else k for k in keys]
    kwargs = {"unique": unique}
    if name:
        kwargs["name"] = name
    if partial:
        kwargs["partialFilterExpression"] = partial
    return IndexModel(spec, **kwargs)


def _by_id():
    return _ix(ORG, "id", unique=True, name="org_id")


INDEXES: dict[str, list[IndexModel]] = {
    "organizations": [_ix("id", unique=True, name="id"), _ix("code", unique=True, name="code")],
    "roles": [_ix("id", unique=True, name="id"), _ix("name", unique=True, name="name")],
    "users": [
        _by_id(),
        _ix("email", unique=True, name="email_unique"),
        _ix(ORG, "role_id", name="org_role"),
    ],
    "borrowers": [
        _by_id(),
        _ix(ORG, "borrower_ref", unique=True, name="org_borrower_ref"),
        _ix(ORG, "assigned_agent_id", name="org_agent"),
    ],
    "loan_accounts": [
        _by_id(),
        _ix(ORG, "loan_ref", unique=True, name="org_loan_ref"),
        _ix(ORG, "borrower_id", "dpd_bucket", name="org_borrower_bucket"),
    ],
    "emi_schedule": [_by_id(), _ix(ORG, "loan_id", "instalment_no", unique=True, name="org_loan_instalment")],
    "transaction_sources": [_by_id(), _ix(ORG, "code", unique=True, name="org_code")],
    "import_jobs": [_by_id(), _ix(ORG, "idempotency_key", unique=True, name="org_idempotency")],
    "payment_transactions": [
        _by_id(),
        _ix(ORG, "source_id", "txn_ref", unique=True, name="org_source_txnref"),
        _ix(ORG, "loan_ref_reported", "txn_at", name="org_loanref_txnat"),
    ],
    "ledger_entries": [_by_id(), _ix(ORG, "loan_id", "posted_at", name="org_loan_posted"), _ix(ORG, "utr", name="org_utr")],
    "verification_records": [_by_id(), _ix(ORG, "txn_id", "verified_at", name="org_txn_verified")],
    "reconciliation_records": [_by_id(), _ix(ORG, "loan_id", name="org_loan"), _ix(ORG, "txn_id", name="org_txn")],
    "exceptions": [
        _by_id(),
        _ix(ORG, "status", "exception_type", name="org_status_type"),
        _ix(ORG, "loan_id", "txn_id", "exception_type", unique=True, name="org_one_open_per_loan_txn_type", partial=_OPEN),
    ],
    "recovery_cases": [_by_id(), _ix(ORG, "agent_id", "status", name="org_agent_status"), _ix(ORG, "loan_id", name="org_loan")],
    "recovery_recommendations": [_by_id(), _ix(ORG, "loan_id", "generated_at", name="org_loan_generated")],
    "recommendation_decisions": [_by_id(), _ix(ORG, "recommendation_id", unique=True, name="org_rec_unique"), _ix(ORG, "loan_id", "at", name="org_loan_at")],
    "recovery_activities": [_by_id(), _ix(ORG, "case_id", "at", name="org_case_at")],
    "audit_logs": [
        _by_id(),
        _ix(ORG, "entity_id", "at", name="org_entity_at"),
        _ix(ORG, "event_type", "at", name="org_event_at"),
        _ix(ORG, "at", name="org_at"),
    ],
}


SECURITY_INDEXES: dict[str, list[IndexModel]] = {"login_attempts": [_ix("email", unique=True, name="email")]}


async def ensure_indexes(db) -> None:
    for collection, models in {**INDEXES, **SECURITY_INDEXES}.items():
        await db[collection].create_indexes(models)
