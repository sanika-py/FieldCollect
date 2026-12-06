import bcrypt

from app.core.config import DEMO_NOW
from app.core.money import rupees_to_paise
from database.seed import data as d

T0 = DEMO_NOW


def _base(doc_id: str, org: str | None = None, **fields) -> dict:
    doc = {"id": doc_id, "created_at": T0, "updated_at": T0}
    if org:
        doc["organization_id"] = d.org_id(org)
    return {**doc, **fields}


def _password_hash(password: str, previous: str | None) -> str:
    if previous and bcrypt.checkpw(password.encode(), previous.encode()):
        return previous
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def build_all(passwords: dict[str, str], previous_hashes: dict[str, str]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {k: [] for k in (
        "organizations", "roles", "users", "borrowers", "loan_accounts", "emi_schedule", "transaction_sources",
        "import_jobs", "payment_transactions", "ledger_entries", "recovery_cases")}
    today = T0.date()

    for org, name in ((d.ORG_A, "Demo Lender A"), (d.ORG_B, "Demo Lender B")):
        out["organizations"].append(_base(d.org_id(org), code=f"DEMO-{org}", name=name, status="ACTIVE", config={"is_synthetic": True, "freshness_hours": 24}))
    for role, perms in d.PERMISSIONS.items():
        out["roles"].append(_base(d.sid("role", role), name=role, permissions=perms))

    user_ids = {}
    for org, key, email, full_name, role, env in d.USERS:
        uid = d.sid("user", org, key)
        user_ids[(org, key)] = uid
        out["users"].append(_base(uid, org, email=email, full_name=full_name, password_hash=_password_hash(passwords[env], previous_hashes.get(email)), role_id=d.sid("role", role), role=role, active=True))

    source_ids = {}
    for org, key, code, name, kind, hours in d.SOURCES:
        sid_ = d.sid("source", org, code)
        source_ids[(org, key)] = sid_
        out["transaction_sources"].append(_base(sid_, org, code=code, name=name, type=kind, is_simulated=True, last_sync_at=d.hours_before_now(hours), status="ACTIVE"))

    loan_ids, schedules = {}, {}
    for spec in d.BORROWERS:
        org, ref, loan_ref = spec["org"], spec["ref"], spec["loan"]
        borrower_id, loan_id = d.sid("borrower", org, ref), d.sid("loan", org, loan_ref)
        loan_ids[(org, loan_ref)] = loan_id
        rows = d.build_schedule(spec, today)
        schedules[loan_id] = rows
        out["borrowers"].append(_base(
            borrower_id, org, borrower_ref=ref, full_name=spec["name"], phone_masked="XXXXXX" + spec["tail"],
            pan_masked="XXXXXX" + spec["tail"][1:] + "F", aadhaar_masked="XXXX XXXX " + spec["tail"],
            assigned_agent_id=user_ids[(org, "agent")] if spec["agent"] else None, is_synthetic=True))
        out["loan_accounts"].append(_base(loan_id, org, loan_ref=loan_ref, borrower_id=borrower_id, ledger_synced_at=d.hours_before_now(1), status="ACTIVE", **d.loan_position(spec, rows, today)))
        for row in rows:
            out["emi_schedule"].append(_base(d.sid("emi", org, loan_ref, str(row["instalment_no"])), org, loan_id=loan_id, **row))

    jobs = {}
    for org in (d.ORG_A, d.ORG_B):
        count = sum(1 for p in d.PAYMENTS if p[0] == org)
        job_id = d.sid("import", org)
        jobs[org] = job_id
        first_source = next(v for (o, _), v in source_ids.items() if o == org)
        out["import_jobs"].append(_base(job_id, org, source_id=first_source, file_ref=f"seed-sample-{org.lower()}.json", idempotency_key=f"seed-org-{org.lower()}-v1", status="DONE",
                                        records_total=count, records_inserted=count, records_duplicate=0, records_rejected=0, rejected_report=[], started_at=T0, finished_at=T0))

    borrower_of = {s["loan"]: s["ref"] for s in d.BORROWERS}
    for org, loan_ref, src, utr, mode, amount, status, txn_at, posted_at, ledger_amount in d.PAYMENTS:
        loan_id = loan_ids[(org, loan_ref)]
        sync = next(h for o, k, _c, _n, _t, h in d.SOURCES if o == org and k == src)
        out["payment_transactions"].append(_base(d.sid("txn", org, src, utr), org, txn_ref=utr, source_id=source_ids[(org, src)], import_job_id=jobs[org], loan_ref_reported=loan_ref,
                                                 borrower_ref_reported=borrower_of[loan_ref], amount_paise=rupees_to_paise(amount), mode=mode, source_status=status, txn_at=txn_at,
                                                 ingested_at=d.hours_before_now(sync), raw_payload={"simulated": True, "channel": mode, "note": "synthetic demo record"}))
        if ledger_amount is not None:
            out["ledger_entries"].append(_base(d.sid("ledger", org, utr), org, loan_id=loan_id, ledger_ref=f"LED-{utr[-6:]}", utr=utr, amount_paise=rupees_to_paise(ledger_amount), posted_at=posted_at, is_simulated=True))

    for ref, priority in (("BRW-003", "HIGH"), ("BRW-001", "MEDIUM"), ("BRW-002", "MEDIUM")):
        loan_ref = next(s["loan"] for s in d.BORROWERS if s["ref"] == ref)
        out["recovery_cases"].append(_base(d.sid("case", d.ORG_A, ref), d.ORG_A, loan_id=loan_ids[(d.ORG_A, loan_ref)], agent_id=user_ids[(d.ORG_A, "agent")], status="OPEN", priority=priority,
                                           next_follow_up_at=T0 + d.timedelta(days=1)))
    return out
