# FieldCollect Project Brain

Last updated: Step 4 (authentication and roles). Synthetic data only. Source documents: `design.md` (Payline reference), FieldCollect Build Book (Parts 1 and 2, 47 pages).

## 1. Project Overview
Verification-first debt recovery and account verification MVP for Indian banks, NBFCs and digital lenders. It consolidates borrower, loan, payment and lender-ledger records, verifies each payment, reconciles it against the lender ledger, raises exceptions, and recommends the next permissible recovery action using fixed rules. A person acts; the system never contacts a borrower or moves money. All data is synthetic and labelled.

Central principle: no recovery action may be recommended or initiated on an account position that has not been sufficiently verified against the latest payment and lender records.

## 2. Problem Statement
Recovery actions get taken on stale or inconsistent borrower and payment data (payment already made, ledger not updated, amount mismatch, duplicate, stale source).

## 3. Product Vision
Answer one question: "Should we contact this borrower, given what we can verify right now?"

## 4. Target Users
- Recovery Manager (MANAGER): dashboard, all accounts in own organisation, approve or override recommendations, assign cases/exceptions.
- Recovery Agent (AGENT): assigned borrowers only; 360, run verification, record activities, request escalation.
- Operations/Admin (ADMIN): users and roles, exceptions queue, audit search, imports and sync status, configuration, seed reset (demo mode only). Compliance/Risk persona is merged into this role.
- All roles: own organisation's data only.

## 5. MVP Scope
Source: Build Book Part 1 section 2.

| Capability | Status |
|---|---|
| Auth + RBAC (3 roles) | BUILD |
| Borrower management + 360 view | BUILD |
| Loan management (EMI schedule, outstanding, DPD bucket) | BUILD |
| Verification engine (10 checks, 8 statuses) | BUILD (core) |
| Reconciliation + discrepancy detection | BUILD (core) |
| Recovery recommendation (rule table, enum) | BUILD |
| Collector workspace (cases, follow-ups, notes) | BUILD |
| Audit logs (append-only) | BUILD |
| Dashboard from real DB numbers | BUILD |
| Analytics and reporting | SIMULATE (3-4 KPI items; overview + CSV export) |
| Real integrations (gateways, UPI/NACH/IMPS, Account Aggregator, RBI/DPDP systems) | SIMULATE (SourceAdapter + seeded JSON/CSV, labelled simulated) |
| Borrower self-service portal | DEFER (Roadmap panel text only) |
| AI assistant / NLP / transcription | DEFER |
| Predictive default-risk | DEFER |
| Mobile app, email/chat channels | DEFER |
| Prometheus/Grafana, cloud DR | DEFER (health endpoint only) |

Excluded: autonomous calling, WhatsApp/borrower-facing AI, automatic collection or money movement, predictive scoring, generative-AI financial calculations, bank-by-bank integrations, microservices, automated legal notices, bureau/AA integrations. Deferred items must never be clickable controls that do nothing.

Cut list if behind (in order): CSV export, audit reports page, admin user editing, advanced filters, dashboard charts (keep KPI numbers), case escalation UI. Never cut: verification, reconciliation, recommendation rules, RBAC, tenant isolation, import idempotency, audit logging.

## 6. Functional Requirements
12 mandatory features: auth/RBAC, dashboard, borrower search, borrower 360, loan and payment history, transaction verification, reconciliation, discrepancy detection, rule recommendations, case management, audit logs, responsive UI.

Workflow naming (canonical, used in code/API/audit): FETCH, CONSOLIDATE, VERIFY, RECONCILE, ASSESS, RECOMMEND, ACT, MONITOR.

## 7. Non-Functional Requirements
No dead controls; loading, empty and error states on every list; server-side validation; passwords hashed; money as integer paise (no floats); audit append-only with no update/delete API; organization_id on every business record; tenant context from the session only; demo banner "Demo mode — synthetic data" on every screen; masking of phone/PAN/Aadhaar (last 4 only); consistent error format `{ "error": { "code", "message" } }`; correlation ID per request; rate limit on login and imports; idempotency keys on imports and approvals.

India rules: modes UPI, NACH, IMPS, NEFT, cash-at-branch; UTR 12-digit numeric for UPI RRN, alphanumeric for NEFT/IMPS; display ₹1,23,456.00; DPD buckets Current, 1-30, 31-60, 61-90, 90+; contact window 08:00-19:00 local, no contact while a payment is unreconciled, every attempt logged (configurable flags, not legal advice).

## 8. Technology Stack (actual, confirmed in Step 1 from the running pod)

| Layer | Actual | Notes |
|---|---|---|
| Frontend | React 19.0.0, react-router-dom 7.18.4, Tailwind 3.4.17, CRACO 7.1.0 + react-scripts 5.0.1, yarn 1.22, Node 24.19 | shadcn/ui components in `frontend/src/components/ui/`, `sonner` toasts, `recharts` 3.6.0, `lucide-react` icons, `axios` 1.20. JavaScript (CRA), not TypeScript. |
| Backend | FastAPI 0.141.1, uvicorn, Python 3.11.18, Pydantic 2.14, Motor 3.7.1 / PyMongo 4.18.3, bcrypt 4.1.3, pytest 9.2 | Entry point is `/app/backend/server.py` (supervisor-managed, port 8001). Modular code goes in `/app/backend/app/...` and is imported by `server.py`. |
| Database | MongoDB 7.0.48 (local in preview, managed Atlas after first publish) | Accessed only via `MONGO_URL` / `DB_NAME` env. |
| Auth | Custom JWT in an httpOnly cookie + bcrypt (decided, D-004) | Build Book: JWT in httpOnly cookie + bcrypt, seeded demo users. Earlier approved plan: Emergent-managed Clerk. Decide before Step 4. |
| Hosting | Emergent Publish (`<appname>.emergent.host`), supervisor + Kubernetes ingress | `/api/*` -> port 8001, everything else -> port 3000 in preview. |
| Money | Integer paise (`*_paise` fields) | Python `Decimal` used only to parse input strings. No floats. See D-002. |
| Tests | pytest (unit + integration), platform testing agent for browser/API runs | |
| Monitoring | `GET /api/health` -> `{status, db, version}` + audit log | Prometheus/Grafana deferred. |

Step 2 confirmed in the running app: React 19 + Tailwind 3.4 build and hot-reload, FastAPI on port 8001 via supervisor (`server.py` imports `app.main`), MongoDB reachable, `GET /api/health` works through the preview URL. Frontend design tokens flow only from `design-tokens.css` into Tailwind (`tailwind.config.js` maps every colour, radius, shadow and type size to `var(--token)`); the template's shadcn HSL variables were removed.

Real-stack deviations from the Build Book (all recorded in section 30): Mongo instead of Postgres; routes under `/api` (platform ingress rule) with `/api/v1` kept as the versioned prefix for business routes, health at unversioned `/api/health`; env names `MONGO_URL`/`DB_NAME` instead of `DB_URL`; CRA/JavaScript instead of Vite/TypeScript; entry `server.py` instead of `app/main.py`.

## 9. Architecture
Modular monolith, one deployable app, seven logical layers:
1. UX: React screens (dashboard, agent workspace, admin, borrower 360, verification, reconciliation).
2. API + access control: REST under `/api/v1`, role guard dependency, tenant context from session, pydantic validation, rate limiting.
3. Application services: borrower, loan, payment, recovery, user, notification (stub).
4. Verification + reconciliation engine: ingest, normalise, validate, match, dedupe, reconcile, classify exceptions.
5. Decision support: rule engine, account classification, recommendation enum, human approval.
6. Data: collections in section 10.
7. Integrations: `SourceAdapter` interface with `SampleFileAdapter` implemented; `LenderAdapter` and `GatewayAdapter` documented stubs.

Request path: Agent -> Frontend -> API -> Auth/RBAC -> Services -> Integration layer -> Normalisation -> Verification -> Reconciliation -> Recommendation -> Recovery workflow -> Frontend result + Audit. Audit is written at every step.

Four facts stored separately per payment (a gateway "success" never implies 3 or 4): (1) transaction verification, (2) payment allocation, (3) ledger reconciliation, (4) outstanding balance confirmation (lender-confirmed vs source-reported).

Tenant isolation without Postgres RLS: every repository function takes `org_id` taken from the authenticated session and injects `organization_id` into every filter, insert and aggregate; no route accepts an organisation id from the client. Cross-tenant lookups return 404. Agent scoping is applied in the service query (`assigned_agent_id`), never only in the UI.

Planned backend layout (adapted to the platform; created only when used):
```
/app/backend/server.py                 entry, includes routers, startup indexes
/app/backend/app/{api,core,models,schemas,services,verification,reconciliation,recommendations,integrations,recovery,audit}
/app/backend/tests
/app/backend/database/seed            fixed demo set + reset
/app/frontend/src/{components/{layout,dashboard,borrowers,verification,reconciliation,recovery,common},pages,hooks,services,context,utils,styles/design-tokens.css}
/app/docs/{architecture.md,api-contracts.md,workflow.md}
/app/{brain.md,TASKS.md,README.md,.env.example}
```

## 10. Database Schema
Build Book Part 1 section 6, unchanged in meaning. Collections (16), each with `id` (UUID string, not ObjectId), `created_at`, `updated_at`; business collections also `organization_id`; money fields end `_paise` (int64); timestamps are UTC ISO datetimes. Historical financial rows are append-only.

| Collection | Key fields | Unique / constraint |
|---|---|---|
| organizations | name, status, config | tenant root |
| users | organization_id, email, password_hash (if custom auth), role_id, active | unique email |
| roles | name (MANAGER, AGENT, ADMIN), permissions[] | |
| borrowers | organization_id, borrower_ref, full_name, phone_masked, pan_masked, aadhaar_masked, assigned_agent_id, is_synthetic | unique (org, borrower_ref) |
| loan_accounts | organization_id, loan_ref, borrower_id, principal_paise, emi_paise, ledger_balance_paise, source_reported_balance_paise, ledger_synced_at, status, dpd, dpd_bucket | unique (org, loan_ref) |
| emi_schedule | organization_id, loan_id, instalment_no, due_date, principal_paise, interest_paise, due_paise, paid_paise, status | unique (loan_id, instalment_no) |
| transaction_sources | organization_id, code, name, type, is_simulated, last_sync_at, status | unique (org, code) |
| import_jobs | organization_id, source_id, file_ref, idempotency_key, status (QUEUED/RUNNING/DONE/FAILED), records_total/inserted/duplicate/rejected, rejected_report, started_at, finished_at | unique (org, idempotency_key) |
| payment_transactions | organization_id, txn_ref (UTR), source_id, import_job_id, loan_ref_reported, borrower_ref_reported, amount_paise, mode, source_status, txn_at, ingested_at, raw_payload | unique (org, source_id, txn_ref) |
| verification_records | organization_id, txn_id, status, checks[], failed_checks[], evidence_refs[], explanation, verified_at, rule_version | append-only |
| reconciliation_records | organization_id, txn_id, loan_id, ledger_entry_found, ledger_amount_paise, diff_paise, allocation, status, notes | append-only |
| exceptions | organization_id, loan_id, txn_id, reconciliation_id, exception_type, status (OPEN/ASSIGNED/RESOLVED), assigned_to, resolution_note, evidence_refs[], resolved_by, resolved_at | one open row per (loan, txn, type) |
| recovery_cases | organization_id, loan_id, agent_id, status, priority, next_follow_up_at | |
| recovery_recommendations | organization_id, loan_id, action_enum, reason_codes[], evidence_refs[], rule_version, data_fresh_as_of, change_conditions[], requires_approval, approved_by, generated_at | append-only |
| recovery_activities | organization_id, case_id, type, outcome, note, promised_amount_paise, promised_date, at, by | |
| audit_logs | organization_id, actor, event_type, entity_type, entity_id, stage, before, after, at | append-only; no update/delete API |

**Implemented in Step 3** (`app/models/entities.py`, `app/core/indexes.py`): all 16 collections above plus a 17th, `ledger_entries` (org, loan_id, ledger_ref, utr, amount_paise, posted_at, is_simulated), because Build Book 15.3 needs lender-ledger rows and none of the 16 tables holds them (D-014). Pydantic models use `extra="forbid"` and `StrictInt` for every `*_paise` field, so a float or a stray field cannot be inserted through the seed or the audit logger. Dates (`due_date`, `promised_date`) are ISO strings; timestamps are timezone-aware UTC BSON datetimes. Indexes are created at app start and by every seed reset (idempotent). Verified live: every business index starts with `organization_id`; the only exceptions are `organizations`, `roles` (tenant-free) and `users.email_unique` (login needs a global lookup before tenant context exists, D-015). Partial unique index on `exceptions` (org, loan_id, txn_id, exception_type) applies only while status is OPEN or ASSIGNED, so a resolved exception can be raised again.

Append-only in code: `TenantRepo` (app/core/repository.py) has insert, find_one, find, count and update_one, and no delete. `update_one` raises `AppendOnlyError` for audit_logs, verification_records, reconciliation_records, recovery_recommendations, payment_transactions and ledger_entries, and refuses a filter or document naming another organisation. `audit/logger.py` exposes only `log_event`. Seed reset is the one deliberate exception: it removes and re-creates the rows of the two demo organisations only (filter `organization_id in [A, B]`), never touches `audit_logs`, and is reachable only through the admin endpoint with DEMO_MODE on or the manual command `python -m database.seed.run`.

Seed set (`database/seed/`, fixed UUIDv5 ids, DEMO_NOW = 2026-12-05T10:00Z, outstanding = sum of unpaid instalment amounts, 12 instalments per loan, interest = 15% of each EMI by integer arithmetic):

| Borrower / loan | EMI | Scenario | Loan position |
|---|---|---|---|
| BRW-001 / LN-1001 (agent) | 8,500 | UPI 412345678901 for 8,500 on 02-Dec, SUCCESS, no ledger entry | DPD 12 (1-30), ledger balance 17,000, source-reported 8,500 |
| BRW-002 / LN-1002 (agent) | 12,000 | UPI 523456789012: source 12,000, ledger 11,500 | DPD 10, partial instalment, ledger 12,500, source 12,000 |
| BRW-003 / LN-1003 (agent) | 6,200 | no payment for 45 days (last 21-Sep, in ledger) | DPD 45 (31-60), balance 18,600 |
| BRW-004 / LN-1004 | 9,000 | NACH debit PENDING (04-Dec) | DPD 4 |
| BRW-005 / LN-1005 | 7,400 | UTR 634567890123 from two sources (SRC-UPI-A and SRC-UPI-B), one ledger entry | DPD 0 |
| BRW-006 / LN-1006 | 10,000 | payment via SRC-BANK-STALE, last sync 5 days before DEMO_NOW | DPD 0 |
| BRW-B01 / LN-B101 (Org B) | 5,000 | one UPI 811122223333 on 10-Oct, in ledger | DPD 25 |

BRW-001/002/003 are assigned to the Org A agent and have open recovery cases (003 HIGH, 001 and 002 MEDIUM); BRW-004 to 006 are unassigned so tests can prove an agent cannot see them. Verification, reconciliation, exception and recommendation tables start empty on purpose: the engines produce those rows when run (Steps 6-8). All five sources are `is_simulated: true`; four Org A sources and one Org B source.

Mongo enforcement: unique compound indexes created at startup; every index starts with `organization_id`; extra indexes borrowers(assigned_agent_id), loan_accounts(borrower_id, dpd_bucket), payment_transactions(loan_ref_reported, txn_at), audit_logs(entity_id, at). Append-only is enforced in the repository layer (no update/delete functions exposed for those collections). Platform deviations: none in meaning; ObjectId `_id` is never returned (UUID `id` is the public key, `_id` excluded in all projections).

## 11. API Contracts
Build Book Part 1 section 7 (base `/api/v1`; health unversioned at `/api/health`). Endpoint status after Step 4 (all TESTED, see section 23): `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `GET /api/v1/borrowers` (limit 1-100, skip), `GET /api/v1/borrowers/{id}` (a minimal slice built early so the tenant and agent-scope tests have something real to hit; Step 5 extends it with filters, loans and the 360 view), `POST /api/v1/admin/seed/reset` (now proven live: admin 200, agent and manager 403, no cookie 401). Earlier note, still true for everything else: NOT IMPLEMENTED.

Endpoint status before Step 4 (kept for history): `GET /api/health` IMPLEMENTED and TESTED (Step 2/3). `POST /api/v1/admin/seed/reset` IMPLEMENTED; guards (401 without a session, 403 for AGENT and MANAGER, 403 when DEMO_MODE is off) and the reset itself are TESTED with a stubbed session; in the running app it answers 401 until Step 4 adds sessions. Everything else: NOT IMPLEMENTED. Error body for every error: `{"error":{"code","message"}}` (AppError, HTTP and validation errors).

Groups: `/auth/{login,refresh,logout,me}`; `/users`, `/roles`; `/borrowers`, `/borrowers/{id}`; `/loans`, `/loans/{id}`, `/borrowers/{id}/loans`; `/imports`, `/imports/{id}`; `/transactions`, `/transactions/{id}`; `/verification/run`, `/verification/{id}`, `/borrowers/{id}/verification`; `/reconciliation/run`, `/reconciliation`, `/reconciliation/{id}`; `/exceptions`, `/exceptions/{id}`, `/exceptions/{id}/assign`, `/exceptions/{id}/resolve`; `/recovery/cases`, `/recovery/recommendations`, `/recovery/recommendations/{id}/approve`, `/recovery/activities`; `/dashboard/summary`; `/audit-logs`, `/audit-logs/{entity_id}`; `/reports/overview` (`?format=csv`); `/admin/seed/reset` (admin, DEMO_MODE only); `GET /api/health` (public).

Rules: errors `{ "error": { "code", "message" } }`; pagination/sorting/filtering on lists; imports return 202 + job id; idempotency keys on imports and approvals; login/imports rate limited; correlation ID per request.

Step 8 additions (all TESTED, iteration_7.json and iteration_8.json). Recommendations: `POST /api/v1/recommendations/run` body `{borrower_id?}`; `GET /api/v1/recommendations?action=&borrower_id=` (latest per loan, PROCEED first by priority_score, then by effective action; each item carries action, label, effective_action, reason_codes, evidence_refs, source_records, unresolved, data_fresh_as_of, rule_version, change_conditions, requires_approval, approval_state, decision, contact_allowed, priority_score, case_id); `POST /api/v1/recommendations/{id}/approve` `{note?}`, `/reject` `{reason}`, `/override` `{action, reason}` (MANAGER or ADMIN only, 403 for AGENT; 409 APPROVAL_NOT_REQUIRED, NOT_OVERRIDABLE, ALREADY_DECIDED, STALE_RECOMMENDATION). Cases: `GET /api/v1/cases` (agents see only their own), `POST /api/v1/cases` `{loan_id, agent_id?, priority?, next_follow_up_at?}` (MANAGER), `GET /api/v1/cases/{id}` (activities and the conduct checklist), `POST /cases/{id}/assign` (MANAGER), `/follow-up`, `/status` (MANAGER, OPEN or CLOSED), `/escalate` `{reason}` (409 ALREADY_ESCALATED), `POST /cases/{id}/activities` `{type: CALL|VISIT|NOTE|PROMISE_TO_PAY, outcome, note, promised_amount (rupees string), promised_date}` (CALL and VISIT return 409 RECOVERY_NOT_ALLOWED unless contact is allowed). Org B gets 404 on every org A record.

Step 7 additions (all TESTED; MANAGER and ADMIN only, AGENT gets 403): `POST /api/v1/reconciliation/run` body `{borrower_id?}` (omit for the whole organisation) returns records, `exceptions_opened`, `exceptions_existing`, `exceptions_already_resolved`, counts; `GET /api/v1/reconciliation?borrower_id=&status=&skip=&limit=` (latest record per payment); `GET /api/v1/reconciliation/{id}` (txn side, ledger side, `comparison` rows with MATCH, DIFFERENT or MISSING, diff, allocation, balance_state, balance); `GET /api/v1/exceptions?status=&type=&borrower_id=` with a status summary; `GET /api/v1/exceptions/{id}` (plus linked reconciliation and history); `GET /api/v1/exceptions/assignees`; `POST /api/v1/exceptions/{id}/assign {assignee_id}`; `POST /api/v1/exceptions/{id}/resolve {resolution_note, evidence_refs[]}`. Errors: ALREADY_RESOLVED 409, INVALID_ASSIGNEE 422.

Step 6 additions (all TESTED): `POST /api/v1/imports` (202), `GET /api/v1/imports`, `GET /api/v1/imports/{id}` (ADMIN, MANAGER); `GET /api/v1/transactions?borrower_id=&skip=&limit=` (any role, agents scoped); `POST /api/v1/verification/run` body `{borrower_id}` or `{txn_ids: [..<=50]}` (MANAGER, AGENT; ADMIN gets 403; agents get 404 outside their borrowers); `GET /api/v1/verification/{id}`; `GET /api/v1/borrowers/{id}/verification` (payments with their latest result, overall worst status). Result shape: `verification_id, txn_id, txn_ref, borrower_ref, loan_ref, status, checks[{name,passed,detail}], failed_checks[], source_refs[], verified_at, explanation, rule_version, is_simulated`. Error codes: IDEMPOTENCY_KEY_REQUIRED 400, INVALID_FILE 422, INVALID_SCHEMA 422, FILE_TOO_LARGE 413, SOURCE_NOT_SIMULATED 422, IDEMPOTENCY_CONFLICT 409. Borrower 360 `latest_verification` is the most serious latest result across payments, and `overall_verification` (new) is the overall status described in section 12; `GET /borrowers/{id}/verification` returns `overall_status` plus `overall`.

Step 5 additions (TESTED, iteration_3.json): `GET /api/v1/borrowers` now takes `q` (name, borrower ref, loan ref), `status`, `dpd_bucket` (0, 1-30, 31-60, 61-90, 90+), `verification`, `agent` (id or `unassigned`), `skip`, `limit`; returns items with masked phone, outstanding, last payment, verification status, DPD and agent, plus `total` and the agent list for non-agent roles. `GET /api/v1/borrowers/{id}` returns the 360 payload: profile (masked), loans with separate `source_reported` and `lender_confirmed` balances and a provisional flag, 12-row EMI schedule, payments, latest verification, reconciliation history, activities, latest recommendation or null, and sync blocks (`as_of`, freshness hours, per-source last sync). Out-of-scope reads return 404 (no existence leak). Invalid enum values return 422.

## 12. Verification Workflow
Statuses (8, fixed): VERIFIED, PENDING_CONFIRMATION, MISMATCH, DUPLICATE, FAILED, STALE_DATA, MANUAL_REVIEW, UNVERIFIED.

Module A, per transaction (10 checks, each a pure function, unit-testable): 1 load txn/source/borrower/loan; 2 normalise (trim, uppercase UTR, amount to paise, timestamp to UTC); 3 UTR format for the mode; 4 source registered/active/authorised (source down -> UNVERIFIED); 5 source status (pending -> PENDING_CONFIRMATION; failed/reversed -> FAILED); 6 duplicate on (source, UTR) and same amount+loan within 24h with a different UTR (-> DUPLICATE or MANUAL_REVIEW); 7 loan and borrower reference match; 8 freshness (source sync older than threshold, default 24h -> STALE_DATA); 9 evidence sufficiency (reference + status + timestamp present); 10 emit result with every check listed and write audit.

**As built in Step 6 (TESTED).** Code: `app/integrations/{base,sample_file}.py`, `app/verification/{normalize,rules,engine}.py`, `app/services/{imports,transactions}.py`, `app/api/{transactions,verification}.py`, rule version `verify-v1`.
The ten checks, in order, each a pure function returning `{name, passed, detail}`: `utr_format` (UPI/IMPS 12 digits, NACH `NACH`+11 digits, NEFT 16 chars, CASH_AT_BRANCH 6-20 alphanumerics), `source_registered_active`, `source_status`, `duplicate_check`, `loan_borrower_match`, `freshness` (source `last_sync_at` older than `FRESHNESS_HOURS`, evaluated on the demo clock), `evidence_sufficiency`, `amount_sanity` (0 < amount <= Rs 1 crore and <= loan principal), `timestamp_sanity` (not in the future, not older than 730 days), `source_availability`.
Mapping of a failed check to a status candidate (the engine takes the highest by precedence): utr_format, amount_sanity -> FAILED; source_status -> PENDING_CONFIRMATION if the source says PENDING, else FAILED; duplicate_check -> DUPLICATE when the same UTR appears on another record in the organisation, MANUAL_REVIEW when only the same loan, amount and a time within 24 h appear under another UTR; loan_borrower_match -> MISMATCH; freshness -> STALE_DATA (UNVERIFIED if the source is unknown or never synced); source_registered_active, evidence_sufficiency, source_availability -> UNVERIFIED; timestamp_sanity -> MANUAL_REVIEW.
**Borrower-level overall status (rule changed at Checkpoint 2, decision D-030; code `app/verification/aggregate.py`, used by the borrower list, the 360 view and the verification view).** It is computed on every read from the actual `verification_records`; nothing is stored or edited by hand. For each payment of the borrower (every payment on the borrower's loans), take its latest record; a payment with no record counts as UNVERIFIED. The overall status is the highest-precedence of those statuses by the same order as above (FAILED > DUPLICATE > MISMATCH > STALE_DATA > UNVERIFIED > PENDING_CONFIRMATION > MANUAL_REVIEW > VERIFIED). So VERIFIED requires at least one payment and every payment's latest result to be VERIFIED; a never-run payment gives UNVERIFIED (reason `PAYMENTS_NOT_VERIFIED`); a pending payment gives PENDING_CONFIRMATION unless something higher exists; FAILED, DUPLICATE, MISMATCH and STALE_DATA are never hidden by another payment's VERIFIED; a borrower with no payments is UNVERIFIED (reason `NO_PAYMENTS`). Ties in time between two records of one payment are broken by `created_at`. Per-payment statuses are returned unchanged. Responses carry `overall` / `overall_verification` = `{status, total, with_result, never_run, reason}`.

Scope of VERIFIED: the payment record from the (simulated) source passed all ten checks. It does not confirm the lender ledger or the balance; that is reconciliation (Step 7). Verification never writes `ledger_entries` or any loan balance field (tested by snapshot before and after).
Both seeded BRW-005 payments are DUPLICATE (symmetrical, deterministic). BRW-002's Rs 500 ledger difference is a Step 7 matter, so its payment is VERIFIED here.
Import flow: `POST /api/v1/imports` (ADMIN or MANAGER; multipart `file` + `source_code`; header `Idempotency-Key` 8-100 chars). Checks before any job exists: key, non-empty, <= 1 MiB (413), .csv/.json only, parseable, <= 5000 records, CSV header has the 7 required columns (422), source exists in the organisation (404), source is simulated and not disabled (422). Same key + same file + same source replays the same job (202, `replayed: true`); same key with a different file or source is 409. The job is QUEUED, then processed by a FastAPI background task: each record is normalised (rejects: missing field, invalid amount, JSON float, unknown mode or status, timestamp without offset), inserted with `raw_payload` exactly as received, and counted inserted / duplicate (unique index) / rejected (reason report, first 200). A bad UTR is not rejected at import; it is stored and comes out FAILED at verification. Imports do not move a source's `last_sync_at` (a sample file must not make a source look fresh).
Audit: import creation and completion (stage FETCH, `IMPORT_CREATED`, `IMPORT_COMPLETED`), each verification (stage VERIFY, event `VERIFY`, entity = the verification record id).

Precedence when several apply (highest wins): FAILED > DUPLICATE > MISMATCH > STALE_DATA > UNVERIFIED > PENDING_CONFIRMATION > MANUAL_REVIEW > VERIFIED. VERIFIED requires every check to pass.

Response body: `verification_id, txn_id, status, checks[{name,passed,detail}], failed_checks[], source_refs[], verified_at, explanation`. Records are never overwritten; a re-run appends a new record.

## 13. Reconciliation Rules
Module B, per loan: 11 find ledger entry by UTR, else by (date +/- 1 day, amount); 12 compare amounts, any paise difference -> MISMATCH with exact `diff_paise`; 13 check allocation (instalment, principal/interest/fee split) from lender rules if present, otherwise mark balance "provisional"; 14 check reversals and fees; 15 compare source-reported vs lender-confirmed balance; 16 emit reconciliation record and exception class, write audit.

Exception classes: PAYMENT_NOT_IN_LEDGER, AMOUNT_DIFFERENCE, DUPLICATE_REFERENCE, STALE_SOURCE, SOURCE_UNAVAILABLE, ALLOCATION_UNKNOWN. States: OPEN -> ASSIGNED -> RESOLVED; resolve requires `resolution_note` and `evidence_refs[]` (both mandatory); one open exception per (loan, txn, type).

**As built in Step 7 (TESTED).** Code: `app/reconciliation/{matcher,engine}.py` (pure), `app/services/{reconciliation,exceptions}.py`, `app/api/reconciliation.py`; engine version `recon-v1`. Reconciliation reads the ledger and the payment sources; it never writes `ledger_entries`, loan balances or payment rows (tested by snapshot).
Matching: ledger entry with the same UTR = EXACT (match type UTR); else exactly one unclaimed ledger entry of the same loan with the same amount posted within 24 h of the payment and whose UTR does not belong to another payment = FUZZY (DATE_AMOUNT, no exception, flagged in notes); more than one candidate or none = NONE. A ledger entry is claimed by one payment only.
Per payment (the difference is always source minus ledger, in integer paise): no match -> PAYMENT_NOT_IN_LEDGER with the full amount, unless the source says PENDING (record NOT_IN_LEDGER, deferred, no exception) or says FAILED/REVERSED (both sides agree nothing was collected, MATCHED); match with a different amount -> AMOUNT_DIFFERENCE (a FAILED/REVERSED payment that the ledger holds as paid also lands here with a negative difference); a payment whose reference is already used by another payment record is a copy: DUPLICATE_REFERENCE on the copy only (canonical payment = earliest `txn_at`, then `ingested_at`, then source code), the copy never raises another type and creates no payment row; source DOWN, DISABLED or unregistered -> SOURCE_UNAVAILABLE; source never synced or older than `FRESHNESS_HOURS` -> STALE_SOURCE (a matched payment can still carry this one); matched payment whose allocation cannot be derived from lender rule data -> ALLOCATION_UNKNOWN.
Lender rule data = optional `organizations.config.allocation_rules` (`mode: EMI_MULTIPLES` means a payment must be a whole number of instalments; `fee_paise` means a difference of exactly that amount is explained and not raised). The seed has none, so every record is `allocation = PROVISIONAL` and the loan `balance_state = PROVISIONAL`; with rules, an allocated, matched payment on a loan whose source-reported and lender-confirmed balances agree gives `CONFIRMED`. Each record stores the balance comparison (`source_reported`, `lender_confirmed`, `difference`, ledger sync time).
Exceptions: one OPEN or ASSIGNED row per (loan, payment, type) (unique index plus a check before insert); a re-run never duplicates it. A RESOLVED exception is not reopened when the new run produces the same fingerprint (type, difference, ledger entry, source amount); if the facts changed a new exception opens. Reconciliation records are append-only (every run appends). Resolve needs a note of at least 5 characters and 1 to 20 evidence references; assign needs an active manager or agent of the same organisation; both refuse an already resolved exception with 409, atomically (the update filters on status). Audit (stage RECONCILE): `RECONCILE` per record, `EXCEPTION_OPENED`, `EXCEPTION_ASSIGNED`, `EXCEPTION_RESOLVED` with before and after.
Seeded result (Org A, 7 payments): BRW-001 PAYMENT_NOT_IN_LEDGER (850000 paise), BRW-002 AMOUNT_DIFFERENCE (50000 paise: source 1200000, ledger 1150000), BRW-003 MATCHED, BRW-004 deferred (pending NACH), BRW-005 one DUPLICATE_REFERENCE (UPI-B copy; payment rows stay 2), BRW-006 matched with STALE_SOURCE. 4 open exceptions. Org B BRW-B01 MATCHED, none.

## 14. Recommendation Logic
Enum: PROCEED (Eligible for authorised follow-up), HOLD (Hold affected recovery action), WAIT (Pending confirmation), REVIEW (Manual review), INVESTIGATE (Investigate), REFRESH_DATA (Refresh data), INSUFFICIENT_EVIDENCE (Insufficient evidence). Rule table, evaluated top to bottom, first match wins:

| # | Condition | Action | Approval |
|---|---|---|---|
| 1 | Any transaction FAILED or DUPLICATE | INVESTIGATE | Manager |
| 2 | Any transaction MISMATCH | REVIEW | Manager |
| 3 | Latest source STALE_DATA | REFRESH_DATA | No |
| 4 | Source UNVERIFIED, or account data incomplete (no loan ref, no ledger sync time) | INSUFFICIENT_EVIDENCE | No |
| 5 | Transaction PENDING_CONFIRMATION | WAIT | No |
| 6 | Transaction VERIFIED but ledger entry missing, or open reconciliation exception | HOLD | Manager to release |
| 7 | Promise-to-pay date in the future | WAIT (reason PROMISE_PENDING) | No |
| 8 | All verified, ledger agrees, no open exception, DPD > 0 | PROCEED | Agent acts; manager approves if DPD 90+ |
| 9 | All verified, DPD = 0 | No action (current) | No |

STEP 8 IMPLEMENTATION (rule_version `rec-v1`, files `backend/app/recommendations/{rules,engine}.py`, `backend/app/recovery/service.py`, `backend/app/api/recovery.py`). The table above is implemented exactly, first match wins, as a pure function `evaluate()`. Input per loan: latest verification record and latest reconciliation record per payment, open (OPEN/ASSIGNED) exceptions, the case promise-to-pay, DPD. Mapping: rule 1 = verification FAILED/DUPLICATE or open DUPLICATE_REFERENCE; rule 2 = verification MISMATCH/MANUAL_REVIEW or open AMOUNT_DIFFERENCE; rule 3 = verification STALE_DATA; rule 4 = UNVERIFIED or never-verified payment, or loan with no ref or no ledger sync time; rule 5 = PENDING_CONFIRMATION; rule 6 = reconciliation not run, payment not in ledger, or any open exception; rule 7 = latest promise date on or after today; rule 8 = DPD > 0 (approval if DPD 90+); rule 9 (DPD 0) has no enum value so it is WAIT with reason ACCOUNT_CURRENT. Output stored append-only in `recovery_recommendations`: action_enum, reason_codes, evidence_refs (verification, reconciliation, exception and payment ids), source_records, data_fresh_as_of (oldest source sync), rule_version, change_conditions, requires_approval, `details` (rule number, dpd, overdue_paise, unresolved discrepancies, priority_score, fingerprint). An identical result (same action, reasons, evidence) is not stored again. priority_score = DPD bucket points (10/20/30/40) + min(overdue per Rs 10,000, 30) + min(days since last call or visit, 30), integer only, set on PROCEED only, used only to order PROCEED first. Approval state is derived from the append-only `recommendation_decisions` collection (APPROVED, REJECTED, OVERRIDDEN; unique per recommendation): PENDING when approval is required and no decision, NOT_REQUIRED otherwise. Manager approves HOLD release, REVIEW, INVESTIGATE and DPD 90+ PROCEED. Override is allowed only for rule 1-4 outcomes, needs a written reason of 10+ characters, can never produce PROCEED (D-034), and is audited. Contact (CALL or VISIT) can be logged only when the newest recommendation is PROCEED (approved if required) or a manager-released HOLD (D-035); otherwise 409 RECOVERY_NOT_ALLOWED and a CONTACT_BLOCKED audit row. The system sends no message to any borrower. Each recommendation stores reason_codes[], evidence rows, source records considered, data freshness, rule_version, unresolved discrepancies, change_conditions[], approver. PROCEED cannot be produced while rules 1-7 match. A manager override needs a written reason and is audited. `priority_score` (DPD bucket, overdue amount, days since last contact) orders the worklist among PROCEED accounts only. AI may never decide; no LLM calls in the MVP.

## 15. Design System
Authority: `design.md` (read in full in Step 1). Tokens, verbatim from design.md section 16 plus `--color-status-orange` (design.md section 2, as carried by Build Book 11.1). They live in ONE file, `frontend/src/styles/design-tokens.css`, and nowhere else.

```css
:root {
  --color-ink: #151515;
  --color-key-lime: #a8d936;
  --color-key-lime-hover: #96c92b;
  --color-key-lime-soft: #eaf5d0;
  --color-white: #ffffff;
  --color-surface: #fafafa;
  --color-surface-soft: #f4f4f4;
  --color-text-muted: #777777;
  --color-border: #e8e8e8;
  --color-chart-purple: #8b12d8;
  --color-chart-pink: #d875b5;
  --color-chart-amber: #d8a13b;
  --color-status-orange: #f39a32;

  --font-sans: "Inter", "Manrope", system-ui, sans-serif;
  --font-size-body: 1rem;
  --font-size-small: 0.875rem;

  --radius-pill: 999px;
  --radius-card: 18px;
  --radius-panel: 32px;

  --shadow-card: 0 12px 32px rgba(20, 20, 20, 0.08);
  --shadow-float: 0 18px 48px rgba(20, 20, 20, 0.12);
  --shadow-nav: 0 4px 18px rgba(20, 20, 20, 0.06);

  --container-max: 1340px;
  --page-gutter: clamp(20px, 5vw, 80px);
  --section-space: clamp(80px, 9vw, 120px);
}
```

Design rules to honour (design.md + Build Book 11): dark ink capsule header (radius 999, shadow-nav), pill buttons 48 px, cards radius 18, panels radius 32, only the three shadow tokens, lime = green never yellow, 80-90% white/neutral, no gradients, no emoji, no sidebar (navigation is the capsule), exactly three KPI cards on the dashboard, no sparkline/percentage without real data, status chips always text + colour, design.md defines no red (failures use ink), spacing scale 4/8/12/16/24/32/48/64/80/96/120, type scale (H1 46-56, H2 36-42, H3 20-24, body 15-17, small 13-14, label 11-12, numeric 25-30), breakpoints <640 / 640-1023 / 1024-1439 / >=1440, focus visible, reduced motion respected, one h1 per page. Marketing hero copy, feature panels, closing CTA, footer, app-download card and partner marks are NOT built (Build Book 11.9). Note: the platform asks for a `data-testid` on every interactive element; this does not conflict with the design.

Open design points: (a) design.md and Build Book 11.4 forbid a sidebar; the earlier approved plan said "desktop left sidebar". Build Book wins unless told otherwise (D-005). (b) design.md says red is absent; the earlier plan said red for failed. Build Book 11.5 (ink for failures) wins unless told otherwise (D-005).

## 16. Frontend Screens
10 screens (Build Book 10): Login (hero pattern + "Sample data" DashboardPreview, desktop only), Dashboard (manager, admin), Borrowers, Borrower 360, Transaction verification, Reconciliation and exceptions, Recommendations, Case management, Audit and reports, Administration. Every control calls a real endpoint; a Roadmap panel lists deferred items as plain text.

Step 5 status: Borrowers list (`/borrowers`) and Borrower 360 (`/borrowers/:id`) are built and browser-verified at 1280, 768 and 390 (cards below 640, no horizontal page scroll). Other screens remain stubs.

Step 9 status: Dashboard (`/dashboard`, manager and admin) and Audit (`/audit`, manager and admin) are built and browser-verified; all 10 screens now have loading, empty, error (with retry) and success states. Dashboard (design.md sections 7 and 11): greeting row with a profile chip and Refresh; exactly three KPI cards (Verified transactions this month, Open reconciliation exceptions, Recovery actions on hold) with the value at the numeric type token (25-30 px); a percentage chip is drawn only when a prior-month value exists (today none, so none shown) and a sparkline only when the weekly series has 2+ real points (only the verified card has one); a weekly verified-payment-volume line chart with legend, axis labels, faint gridlines and a range label (lime Verified, purple Pending confirmation, amber Needs attention); Accounts needing attention and Recent verifications cards that link to real borrower records; an Operational summary card with labelled rows. Data comes from `GET /api/v1/dashboard/summary`, computed from the database per request, organisation-scoped. Audit: filters for event type, entity, who, from and to, a timeline of rows with IST timestamps and a status label, a details toggle (before and after), Show more, and an actor of a different organisation is shown as System. Confirmation dialogs (Go back / Yes) guard approve, reject, override, release hold and resolve exception. Inline success messages on activity and case actions. Accessibility: 2 px ink focus outline (lime on ink), muted text token darkened to `#6b6b6b` (5.33:1 on white, 4.85:1 on the softest surface; D-038), skip link moves focus to main. Responsive: no horizontal page scroll at 390, 768, 1280 and 1440 px on every screen; header menu collapses on mobile; tables become cards below 640 px.

## 17. Security and Permissions
Role matrix: admin only for user management and seed reset; manager for approvals and dashboard; agent only for assigned borrowers and own cases; no auth -> 401; any role gets 404 for another organisation's record.

Implemented in Step 4 (custom JWT, D-004):
- Passwords: bcrypt (cost 12, per-user salt). Unknown emails still run a dummy bcrypt check so response time does not reveal whether an account exists; the 401 body is identical for a wrong password and an unknown email.
- Session: JWT HS256 signed with `JWT_SECRET` (env, fail-fast), claims sub, org, role, iat, exp (8 hours), in cookie `fc_session`: HttpOnly, Secure, Path=/, Max-Age 28800, SameSite=Lax as sent by the app. The preview edge rewrites it to `SameSite=None; Partitioned` (observed in curl and in the browser); the cookie is therefore only sent from the app's own top-level site in modern browsers. No token is kept in localStorage or sessionStorage and the cookie is invisible to `document.cookie` (checked in the browser).
- Every request re-reads the user (organisation + id + active) from the database. Role and organisation come from that row, never from the token claim or the request, so a deactivated user or a changed role takes effect at once. Forged, expired, `alg: none` and garbage tokens give 401 (tested).
- Tenant isolation: `TenantRepo(db, actor.organization_id)` adds the organisation to every query; a filter or document naming another organisation raises. No route accepts an organisation id from the client (a query-string `organization_id` is ignored, tested).
- Agent scope: `services/borrowers.py` adds `assigned_agent_id = actor.user_id` for AGENT in the service layer, so list and detail both enforce it; unassigned or other-org ids return 404, not 403, so existence is not revealed.
- Lockout: 5 consecutive failures lock an email for 15 minutes (429 `ACCOUNT_LOCKED`, even with the right password); a success resets the counter; unknown emails are throttled identically (no account enumeration). State is in `login_attempts` (tenant-free security collection, unique email index).
- Cross-site writes: a middleware answers 403 `CSRF_BLOCKED` to POST/PUT/PATCH/DELETE when the browser sends `Sec-Fetch-Site` other than `same-origin` (requests without the header, such as curl and tests, pass). CORS credentials are switched off while `CORS_ORIGINS` is `*`, so a foreign origin cannot read credentialed responses (preflight shows no Allow-Credentials).
- Audit: LOGIN_SUCCESS, LOGIN_FAILED (known users, including the lock flag) and LOGOUT, stage ACCESS, in the user's own organisation. A failed login for an unknown email has no organisation to attach to, so it is only counted in `login_attempts` and written as an application log line without the email or password.
- Postgres row-level security: not applicable (MongoDB).

## 18. Directory Structure
Actual tree after Step 3 (additions to Step 2):
```
backend/app/api/{admin,auth,borrowers}.py   seed reset; login/logout/me; borrower list and detail
backend/app/services/{user,borrowers}.py   authentication and lockout; agent-scoped borrower reads
backend/app/core/{money,security,errors,indexes,repository}.py
backend/app/models/{enums,entities}.py      17 collection models (extra=forbid, StrictInt paise)
backend/app/schemas/admin.py
backend/app/audit/logger.py                 log_event only
backend/database/seed/{data,builder,run}.py
backend/tests/{conftest,test_money,test_seed,test_audit_repo,test_admin_reset,test_auth,test_step3_live_readonly,test_step4_live_auth}.py
```
Frontend unchanged in Step 3. Not created yet: services/, verification/, reconciliation/, recommendations/, integrations/, recovery/, docs/.

## 19. Environment Variables
Names only. Actual names differ from the Build Book where the platform requires it (D-008).
- Backend, platform-provided and protected: `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS`.
- Backend, added in Step 2 (no defaults in code; the app fails fast if missing): `FRESHNESS_HOURS` (24), `DEMO_MODE` (true).
- Backend, added in Step 3: `SEED_PASSWORD_MANAGER`, `SEED_PASSWORD_AGENT`, `SEED_PASSWORD_ADMIN` (random preview values in backend/.env; the seed refuses to run without them; the Org B manager shares SEED_PASSWORD_MANAGER). Production values are set by the owner in Publish > Secrets.
- Backend, added in Step 4: `JWT_SECRET` (random 64 hex in backend/.env) and `COOKIE_SECURE` (`true`; set `false` only for plain-http local runs). Both must be added in Publish > Secrets before publishing, otherwise the backend will not start.
- Frontend, platform-provided: `REACT_APP_BACKEND_URL`.
- The Step 2 prompt lists `DB_URL`; the platform's protected names `MONGO_URL` and `DB_NAME` are used instead, so `.env.example` lists those two.
- Production: `FRESHNESS_HOURS` and `DEMO_MODE` must be added in Publish > Secrets before the first publish, otherwise the backend will not start (Step 11 item).

## 20. Task Status
Mirrors `TASKS.md`. 28 of 35 VERIFIED (T1.1-T1.3, T2.1-T2.3, T3.1-T3.3, T4.1-T4.3, T5.1-T5.3, T6.1-T6.4, T7.1-T7.3, T8.1-T8.3, T9.1-T9.3). Steps 8 and 9 finished. CHECKPOINT 3 reached after Step 9; wait for approval. T3.3 became VERIFIED because the admin reset now runs live. Steps 4, 5 and 6 finished. CHECKPOINT 2 reached after Step 6; wait for approval.

## 21. Files Created and Modified
Step 3 created:
- Backend core: `app/core/{money,security,errors,indexes,repository}.py`; `app/models/{__init__,enums,entities}.py`; `app/schemas/{__init__,admin}.py`; `app/audit/{__init__,logger}.py`; `app/api/{__init__,admin}.py`.
- Seed: `database/{__init__.py}`, `database/seed/{__init__,data,builder,run}.py`.
- Tests: `tests/{__init__,conftest,test_money,test_seed,test_audit_repo,test_admin_reset}.py`; the testing agent added `tests/test_step3_live_readonly.py`.
- Docs: `/app/memory/test_credentials.md` (seed users, no login yet).
Step 4 created: `app/services/{__init__,user,borrowers}.py`, `app/api/{auth,borrowers}.py`, `tests/test_auth.py` (11 tests); the testing agent added `tests/test_step4_live_auth.py` (22 live tests). Step 4 modified: `app/core/security.py` (real session, hashing, JWT), `app/core/config.py` (JWT_SECRET, COOKIE_SECURE, lock and session constants, version 0.4.0), `app/core/indexes.py` (`login_attempts`), `app/core/repository.py` (optional projection), `app/main.py` (routers, CSRF middleware, CORS credentials rule), `backend/.env` (JWT_SECRET, COOKIE_SECURE), `tests/conftest.py` (live-database lock, login_attempts cleanup), `tests/test_step3_live_readonly.py` (version no longer hard-coded; lock). Frontend rewritten: `context/AuthContext.jsx`, `pages/Login.jsx`, `components/layout/RoleGuard.jsx` (adds `SessionLoading`); edited `components/layout/AppHeader.jsx`, `App.js`, `constants/testIds/auth.js`. Docs: `/app/memory/test_credentials.md`, `.env.example`.

Step 3 modified: `app/main.py` (error handlers, admin router, lifespan creates indexes), `app/core/config.py` (APP_VERSION 0.3.0, `DEMO_NOW`), `app/core/database.py` (`tz_aware=True`), `backend/.env` (three SEED_PASSWORD_* keys). Not touched: frontend.

Step 8 files: new `backend/app/recommendations/{__init__,rules,engine}.py`, `backend/app/recovery/{__init__,service}.py`, `backend/app/api/recovery.py`, `backend/tests/test_recommendations_api.py`, `frontend/src/hooks/useRecovery.js`, `frontend/src/constants/testIds/recovery.js`, `frontend/src/components/recovery/{RecommendationCard,DecisionForm,ActivityForm,CaseControls,labels}`, `frontend/src/pages/CaseDetail.jsx`; modified `models/entities.py` (RecommendationDecision, details field), `core/indexes.py`, `core/repository.py` (append-only), `main.py`, `database/seed/run.py`, `frontend/src/App.js`, `pages/Recommendations.jsx`, `pages/Cases.jsx`, `constants/testIds/index.js`. Testing agent added `tests/test_step8_live_recovery.py` and `tests/test_step8b_live_regression.py`.

Step 9 files: new `backend/app/services/dashboard.py`, `backend/app/api/dashboard.py`, `backend/tests/test_dashboard_api.py`, `frontend/src/hooks/useDashboard.js`, `frontend/src/constants/testIds/dashboard.js`, `frontend/src/components/dashboard/{KpiCard,Sparkline,VolumeChart,Panels}.jsx`, `frontend/src/components/audit/{AuditFilters,AuditTimeline}.jsx`, `frontend/src/components/common/ConfirmDialog.jsx`, `/app/memory/CONTROL_CHECKLIST.md`; modified `pages/Dashboard.jsx`, `pages/Audit.jsx`, `components/recovery/{DecisionForm,ActivityForm,CaseControls,RecommendationCard}.jsx`, `components/reconciliation/ResolveForm.jsx`, `pages/CaseDetail.jsx`, `context/AuthContext.jsx`, `components/layout/AppShell.jsx`, `styles/design-tokens.css` (muted token), `backend/app/api/{auth,admin}.py`, `backend/app/main.py`, `backend/tests/test_admin_reset.py`. Testing agent added `tests/test_step9_live_dashboard_audit.py`, `test_step9b_live_retest.py`, `test_step9c_final_live.py`.

## 22. Commands Executed
Step 3:
- `python3 -m pytest tests -q` (49 tests, later 67 with the testing agent's live read-only file).
- `python3 -m database.seed.run` twice against the app database (counts identical both times).
- pymongo read of every collection's count and index list; `curl` of `/api/health` and `POST /api/v1/admin/seed/reset` without credentials.
- One-off pymongo call that dropped leftover `fc_test_*` databases (none existed).
- Incident: mongod aborted (SIGABRT) three times while the first test version created and dropped a fresh database per test. The sandbox's mongod has a 1024 open-file soft limit and each database here holds about 60 index and collection files. Fixed by one reusable `fc_test_<worker>` database per pytest worker, emptied before each test and dropped once at the end (B-010).

## 23. Test Results
Step 3, real output (final run after the last change):
```
$ cd /app/backend && python3 -m pytest tests -q
67 passed in 13.73s
```
(49 of these are the main agent's tests; 18 are the testing agent's live read-only checks against the preview URL and app DB. Report: /app/test_reports/iteration_1.json.)

Main-agent tests by file: test_money 31 (e.g. `"8500.00"` -> 850000 paise, 850000 -> `₹8,500.00`, 12345600 -> `₹1,23,456.00`, 123456789012 -> `₹1,23,45,67,890.12`, negatives, 10 x 0.10 == 1.00, floats/bools/commas/3-decimals rejected); test_seed 8; test_audit_repo 4; test_admin_reset 6 (including the two parametrised role cases).

Seed counts (app database, identical on two consecutive runs):
```
{'organizations': 2, 'users': 4, 'borrowers': 7, 'loan_accounts': 7, 'emi_schedule': 84, 'transaction_sources': 5,
 'import_jobs': 2, 'payment_transactions': 8, 'ledger_entries': 5, 'recovery_cases': 3}   (+ roles: 3)
Org A: 6 borrowers, 6 loans, 72 instalments, 3 users, 7 transactions.  Org B: 1 borrower, 1 loan, 1 user.
```
Determinism: `test_reseeding_twice_gives_identical_rows` compares all 130 non-audit rows after two resets: identical. Password hashes are reused when the same password still verifies, so even those do not change.
Duplicate (source, txn_ref) insert: rejected with `DuplicateKeyError`; the same UTR from a different source is accepted (the BRW-005 case).
Other checks: reset endpoint 401 without session, 403 for AGENT/MANAGER, 403 `DEMO_MODE_OFF` with the flag off, 200 for ADMIN with a stubbed session, restores a tampered DB, writes an audit row to each demo org; audit module exposes only `log_event`; `TenantRepo` hides Org B from Org A, rejects cross-org writes, blocks updates to append-only collections; every `*_paise` value is an int; every business index starts with `organization_id`.
**Checkpoint 1 acceptance review (run against the real code and database; script output reproduced in the Step 3 review report, scratch scripts were in /tmp and are not part of the repo):**
- Collections: all 16 required exist in the app database (`test_database`) plus `ledger_entries`; the template's empty `status_checks` collection is still there (unused, harmless).
- `organization_id`: present on every document of every business collection (users 4/4, borrowers 7/7, loan_accounts 7/7, emi_schedule 84/84, transaction_sources 5/5, import_jobs 2/2, payment_transactions 8/8, ledger_entries 5/5, recovery_cases 3/3; the other business collections are empty). `organizations` and `roles` are tenant-free by design. The model of every business collection declares the field.
- Indexes: 44 non-default indexes; the only business index not starting with `organization_id` is `users.email_unique` (D-015).
- Relationships: Mongo has no foreign keys. A query-based check of 10 references (loan->borrower, instalment->loan, payment->source and import job, ledger->loan, import job->source, borrower->agent, case->loan and agent, user->role) found 0 orphans and 0 cross-tenant links in the seed. Nothing in the database prevents a later write from breaking them; that is the job of service code (Steps 5-8) and is not yet implemented.
- Not enforced by the database: no JSON-schema validators exist on any collection (types and enums are enforced only by the pydantic models used by the seed and `log_event`; a raw database write bypasses them); append-only is enforced in application code only (a raw `update_one` on `audit_logs` succeeded in the scratch test); no cascade rules.
- HTTP surface (from the OpenAPI schema): `GET /api/health`, `POST /api/v1/admin/seed/reset`. No audit route and no PUT, PATCH or DELETE route exists anywhere.
- Demo timestamps: 300 datetime values; `created_at` and `updated_at` are all exactly DEMO_NOW; the only value later than DEMO_NOW is `recovery_cases.next_follow_up_at` (DEMO_NOW + 1 day, intentional); earliest is 2026-09-21 (BRW-003's last payment). Audit rows use the real clock, because they record when an action happened.

Live (preview URL): `GET /api/health` -> `{"status":"ok","db":"connected","version":"0.3.0"}`; `POST /api/v1/admin/seed/reset` -> 401 `{"error":{"code":"NOT_AUTHENTICATED",...}}`.

**Step 4, real output**
```
$ cd /app/backend && python3 -m pytest tests -q          (run twice, final)
100 passed, 7 warnings in 38.80s
```
Breakdown: test_money 31, test_seed 8, test_audit_repo 4, test_admin_reset 6, test_auth 11 (mine, throwaway DB, in-process), test_step3_live_readonly 18 and test_step4_live_auth 22 (testing agent, live preview URL). Required acceptance tests, all passing in test_auth and again live:
1. wrong password -> 401 `INVALID_CREDENTIALS`, body identical to an unknown email, no cookie set.
2. no cookie -> 401 `NOT_AUTHENTICATED` on /auth/me, /borrowers, /borrowers/{id}, /admin/seed/reset.
3. agent POST /admin/seed/reset -> 403 `FORBIDDEN` (manager too); admin -> 200.
4. agent GET BRW-004, BRW-005, BRW-006 -> 404 `NOT_FOUND`; agent list = BRW-001, BRW-002, BRW-003 only.
5. Org A token GET Org B borrower -> 404 (and Org B token for Org A borrowers -> 404); lists never contain the other organisation; `?organization_id=` ignored; login body with an organisation id ignored.
6. passwords, hashes and the field name `password_hash` appear in no response body and no application log line (the database driver's own DEBUG command log is off in the app).
Extra: invalid, expired, alg-none and wrong-secret tokens 401; deactivated user 401; lockout on the 6th attempt 429, other accounts unaffected, unlock after expiry; cookie flags HttpOnly, Secure, SameSite=lax, Path=/, Max-Age=28800 (and Max-Age=0 on logout); cross-site writes 403, same-origin 200; audit rows LOGIN_FAILED, LOGIN_SUCCESS, LOGOUT in the right organisation with no password text.
Live curl against the preview URL (before the testing agent): admin login 200 and cookie `HttpOnly; Secure; Max-Age=28800; Path=/; SameSite=None; Partitioned` (edge rewrite), agent list `['BRW-001','BRW-002','BRW-003']`, agent reset 403, **admin reset 200 with the seed counts**, logout clears the cookie, audit shows LOGIN_FAILED, LOGIN_SUCCESS x2, SEED_RESET in both organisations, LOGOUT.
Testing agent report: `/app/test_reports/iteration_2.json` (no defects; action items below).
One test flake found and fixed: `test_seed_reset_unauthenticated_is_401_and_changes_nothing` failed once because another pytest worker's live admin reset changed the shared app database mid-test; both live files now take a cross-process lock (`live_db_lock`) and the suite passed twice in a row afterwards.

Step 5 tests: full backend suite 106 passed; live read-only suite `tests/test_step5_live_borrowers.py` 14 passed (testing agent, iteration_3.json): search Asha gives BRW-001, DPD 31-60 gives BRW-003, agent sees only BRW-001..003 and gets 404 on others, Org A/B cross reads 404, unauthenticated 401, 360 loads for all six Org A borrowers.

Step 6 tests: whole backend suite `168 passed, 7 warnings in 68.42s`. New: `tests/test_verification_rules.py` (28 passed: normaliser, each check pass and fail, UTR formats by mode, freshness boundary, duplicate exact vs similar, precedence) and `tests/test_verification_api.py` (11 passed: seeded statuses with 10 checks and one VERIFY audit row per result, re-run appends, no float anywhere, ledger and balance snapshot unchanged after import and verification, import counts 2 inserted / 1 duplicate / 1 rejected, raw_payload untouched including CSV whitespace, replay by key, new key inserts 0, key conflicts 409, every validation error, bad UTR FAILED from CSV and JSON, role and tenant isolation, source DOWN and never-synced, unique indexes). Testing agent (iteration_4.json): live suite `tests/test_step6_live_verification.py` 9/9 and frontend all pass.

Check table, live, manager session (PASS/FAIL per check, order UTR, SRC, STAT, DUP, LOAN, FRESH, EVID, AMT, TIME, AVAIL):
```
BRW-001 412345678901     SRC-UPI-A      all PASS                                        VERIFIED
BRW-002 523456789012     SRC-UPI-A      all PASS                                        VERIFIED
BRW-003 303456789001     SRC-UPI-A      all PASS                                        VERIFIED
BRW-004 NACH20261204004  SRC-NACH       STAT FAIL (source still pending)                PENDING_CONFIRMATION
BRW-005 634567890123     SRC-UPI-A      DUP FAIL (same UTR on another record)           DUPLICATE
BRW-005 634567890123     SRC-UPI-B      DUP FAIL (same UTR on another record)           DUPLICATE
BRW-006 706789012345     SRC-BANK-STALE FRESH FAIL (synced 120 h ago, limit 24 h)       STALE_DATA
```

Checkpoint 2 finalisation tests (2026-12-06). Environment: isolated throwaway MongoDB database `fc_test_<worker>` (created per xdist worker, dropped at the end of the session; leftover test databases afterwards: none). The four `*_live_*` test files call the shared preview backend and two of them reset the demo data (`test_step4_live_auth`, `test_step6_live_verification`), so they were NOT run; every other test ran against the isolated database: `120 passed, 7 warnings in 54.78s`. A before/after fingerprint (document count and content hash of every collection) of the live demo database `test_database` was identical, so nothing in it was deleted or changed. New: `tests/test_verification_overall.py` 15 passed (all verified -> VERIFIED; verified + never-run -> UNVERIFIED; verified + pending -> PENDING_CONFIRMATION; verified + failed -> FAILED; every unresolved status beats VERIFIED; the full precedence order for every pair; three unresolved statuses -> DUPLICATE; no payments -> UNVERIFIED; the same results through the real endpoints, the borrower list and the 360 view). One existing test (`test_borrowers.py::test_360_loads_for_all_six_borrowers_with_expected_figures`) pins the exact key set of the 360 payload; the new `overall_verification` key was added to that set and an assertion that all six seeded borrowers are UNVERIFIED before any run; no expected value was relaxed. Afterwards the two read-only live files (`test_step3_live_readonly`, `test_step5_live_borrowers`) were also run against the live backend: 32 passed; they log in, so the live database gained 4 LOGIN audit rows and refreshed login-attempt counters, and no business record changed.
Background-import durability, run on a second server (port 8002) bound to an isolated seeded database, then dropped: (A) sample import returned 202 with a job id, polling showed DONE with 4 total / 2 inserted / 1 duplicate / 1 rejected and the rejection reason; after a graceful stop and restart the same job returned identical counts and status, the transaction count was unchanged (10) and replaying the same key returned the same job and inserted nothing. (B) A 5000-row file was killed with SIGKILL after 98 rows were stored: after restart the job still said RUNNING with 0 inserted (counts are written only at the end), re-submitting the SAME key returned the stuck job without reprocessing, and re-submitting the file with a NEW key finished DONE with 4902 inserted and 98 duplicates, leaving exactly 5000 rows and no double rows. Result: completed jobs are durable across restarts; an interrupted job is not resumed or closed automatically (B-022), but is safely recoverable by re-submitting under a new key. Live demo database counts were unchanged by this test.
Audit, duplicate and money evidence (isolated database, real server): verification_records 7, VERIFY audit rows 7, each record has exactly one audit row with a matching status; import audit rows IMPORT_CREATED 2 / IMPORT_COMPLETED 2 for two real jobs (a replay creates none). First import 2 inserted / 1 duplicate / 1 rejected; same file with a new key 0 inserted / 3 duplicate / 1 rejected; the seeded payment exists once; the unique key (organization, source, txn_ref) is present. Money: 379 `*_paise` fields in the isolated database and 377 in the live database (read-only scan) are all integers, no float anywhere in any document, and no float in any verification response.

Testing agent for Checkpoint 2: `/app/test_reports/iteration_5.json`, isolated suite 120 passed, new read-only live GET suite 4/4, frontend 97% with one low-severity bug (a failed-run alert stayed visible after switching borrower), fixed afterwards (error state reset on borrower change) and re-checked in the browser. Its read-only logins added LOGIN audit rows and refreshed login-attempt counters in the live database; no business collection changed (fingerprint diff showed only `audit_logs` and `login_attempts`).

Step 7 tests: isolated suite `144 passed, 7 warnings in 64.77s` (throwaway `fc_test_*` databases; the live-calling files are excluded and the live fingerprint check showed no business collection changed). New: `tests/test_reconciliation_engine.py` 13 passed (exact, fuzzy window and ambiguity, no stealing of another payment's entry, exact paise differences, duplicates counted once, pending, reversed, failed, source problems, allocation rules, fee, balance comparison, Indian grouping) and `tests/test_reconciliation_api.py` 8 passed (seeded scenarios exactly as above incl. payment rows unchanged and ledger and loan balances untouched, re-run idempotency, detail comparison states, assign and resolve rules with every invalid body, audit rows with before and after, resolved not reopened until facts change, agent 403 and 401, admin allowed, tenant isolation, fuzzy and allocation rules through the API, unknown ids, concurrent resolve gives one 200 and one 409 with a single audit row). Testing agent `/app/test_reports/iteration_6.json`: isolated 142/142 (before my two hardening additions), new read-only live file `tests/test_step7_live_reconciliation_readonly.py` 20/20 (exclude it from the isolated run), frontend 100%. It used its one allowed live write: the BRW-006 STALE_SOURCE exception is now ASSIGNED to the demo agent.

Step 8 browser tests (testing agent, iteration_7 and iteration_8, Chromium): manager Next steps page shows 6 cards with action chip, plain-language reasons, approval state, data freshness and evidence; approve, reject and override open a decision form that needs a written reason and calls the real endpoints; Create case now has an agent picker and shows API errors; Cases list opens a case page with the visible conduct checklist (contact window 8 AM to 7 PM IST), the never-sends-messages note, activity form, follow-up, assign, close and escalate; agent sees only assigned accounts, no approve or override buttons, a saved note survives reload, CALL on a REVIEW account shows the 409 message. 390 px: no horizontal scroll on recommendations, cases and case pages.

## 23b. Step 8 Test Results
Isolated backend tests `tests/test_recommendations_api.py`: 5 passed (six scenarios BRW-001 HOLD, 002 REVIEW, 003 PROCEED, 004 WAIT, 005 INVESTIGATE, 006 REFRESH_DATA with reasons stored; no PROCEED while any blocking condition; agent cannot approve, reject, override or create cases; override rules; contact gate; activity persists across a new login; promise flips to WAIT/PROMISE_PENDING; tenant isolation; unique decision index; escalate once; activity order). Testing agent live API and browser suites: iteration_7.json (15/15 API tests, one HIGH bug: Create case failed with 422 INVALID_AGENT for unassigned borrowers) and iteration_8.json (retest passed, 7/7 regression, 0 critical). Full backend run: 240 passed, 14 failed; all 14 failures are in the live-state files (`test_step7_live_reconciliation_readonly.py`, `test_step8_live_recovery.py`, `test_step8b_live_regression.py`) because the reset tests in the same run wipe the live demo data they read. After priming live data the Step 7 live file passes 20 of 20 (checked). The Step 8 live files change live data and are ordered, so they only pass on fresh seed data (B-029). Live demo data was reset and primed clean after testing.

Step 9 browser tests (testing agent, iterations 9, 10 and 11, Chromium, as manager, agent, admin and manager.b). Final screenshots at 390 and 1280 px are in `/app/test_reports/step9_final_screens/`: dashboard, audit, recommendations, cases, case_detail, borrowers, chart (14 images); first-pass shots are in `/app/test_reports/step9_screens/`. Per screen at 1280 (390): Dashboard shows the ink header capsule, demo banner, greeting row with profile chip, three KPI cards in a row (stacked), chart with legend and both axis labels, then attention and recent cards side by side (stacked), then the operational summary. Audit shows the five filters in one row (stacked), the event count and the timeline. Recommendations and Cases show cards and tables (cards below 640 px). Console: zero application errors or warnings on all screens for all roles (the only line is a platform script's headless-bot notice). Control checklist (`/app/memory/CONTROL_CHECKLIST.md`): 34 of 34 lines ticked after the third run, with the first run's failures (skip link, nav roles in the checklist, case success message, duplicate key, chart warning and clipped label, 401 console lines, manager reopen of an escalated case) fixed and retested. Real writes the testing agent made on live demo data were reset and re-primed afterwards.

## 23c. Step 9 Test Results
Isolated backend tests `tests/test_dashboard_api.py`: 3 passed (every KPI and summary figure equals a direct count from the database: total accounts, borrowers, active loans, lender-confirmed outstanding, verified, pending, needs-attention payments, open exceptions 4, actions on hold 1, verified this month, eligible 1, cases assigned, DPD buckets, accounts needing attention 4; no percentage chip and no sparkline when there is no prior value or only one point; agent 403; org B isolation; audit filters by event type, entity, actor and dates; foreign actor ids cannot be probed; /auth/session quiet when signed out). `tests/test_admin_reset.py`: org B reset rows carry the system actor. Testing agent: iteration_9.json (first pass, 13/13 API, several UI defects), iteration_10.json (7 of 10 fixes confirmed), iteration_11.json (all fixes confirmed, 13/13 final API tests, 0 critical). Full backend run: 271 passed, 15 failed; all 15 failures are in the live-state files `test_step3_live_readonly.py`, `test_step7_live_reconciliation_readonly.py`, `test_step8_live_recovery.py`, `test_step8b_live_regression.py` and `test_step9_live_dashboard_audit.py`, which read live demo data that the reset tests in the same run wipe (B-029). After priming, the Step 7 and Step 9 live files pass (33 passed). Live demo data was reset and primed clean at the end.

## 23d. Post-import re-verification (after the GitHub import)
The import contained no backend/.env or frontend/.env, the platform secrets file was empty and the database held only `status_checks`. With the user's approval: both .env files recreated (platform defaults plus new random JWT_SECRET and SEED_PASSWORD_*; values only in memory/test_credentials.md; .env is gitignored), seed loaded into the empty database (same counts as section 23) and primed. design.md and the Build Book PDF are NOT in the repository; only their tokens and rules as recorded here and in frontend/src/styles/design-tokens.css are available. `.env.example` is referenced in README but missing from the repo.
Results (real output): isolated suite `170 passed, 138 skipped, 7 warnings in 105.77s`, live DB fingerprint (20 collections) unchanged; tests/test_verification_overall.py 15 passed; live aggregation before any run all UNVERIFIED (BRW-005 never_run 2), partial run BRW-005 DUPLICATE with never_run 1, primed table identical to section 23; durability on port 8002 with throwaway fc_durability: DONE survives restart, replay returns same job, rows 8 -> 10 unchanged by replay; browser: Verification success, error ("Payments could not be loaded." + Try again), recovery after retry, dashboard loading; auth and role matrix as in TASKS.md. Hard-kill durability not repeated (B-022 stands).
B-038 (note): tests/step10_retest_manager.py and step10_retest_roles.py hard-code an old preview URL (the import rewrote it); they are scratch scripts, not part of the pytest suite.

## 23e. Step 10 Test Results (Build Book Part 1 section 15.2, run after the re-import)
All backend tests run against the isolated throwaway database `fc_test_<worker>`; the live demo database fingerprint (20 collections, count + content hash) was identical before and after every run, and no `fc_test_*` database remained.
```
$ python3 -m pytest tests/test_spec_a_to_j.py tests/test_security_matrix.py -v      (before test changes)
18 passed in 23.82s   (A_verified, B_pending, C_mismatch, D_duplicate, E_stale, F_overdue, G_tenant_isolation, H_idempotent_import, I_audit_completeness, J_exception_lifecycle;
                       every_route_is_in_the_role_matrix, every_api_route_requires_login, role_matrix[admin|manager|agent], login_cookie_is_httponly_and_no_token_in_body, invalid_input_never_returns_500[manager|agent])
$ python3 -m pytest tests/test_spec_a_to_j.py -n 0 -q                                (after strengthening G and adding the second-agent test)
11 passed in 15.95s
$ python3 -m pytest tests -q                                                         (full isolated suite)
171 passed, 138 skipped, 7 warnings in 112.12s   (skipped = every *_live file, which calls or resets the shared preview DB)
```
Test changes (stricter only; no expected value relaxed, no guard disabled): test G had `... ["records"] if False else []`, so the reconciliation list was never checked for Org B rows, and Org B has no seeded agent, so the Org B case was never created and the case-by-id 404 checks were silently skipped. Now G inserts an Org B agent into the test database only, asserts the case is created (201), checks 404 on GET case, activities, escalate and 404/422 on assign, follow-up and status, and checks the reconciliation and imports lists for leaks. New `test_agent_cannot_fetch_another_agents_borrower`: a second Org A agent (test database only) owns BRW-004; the owner gets 200, the demo agent gets 404 on the borrower, its verification view, verification run, loan, transactions and verification records, and BRW-004 appears in none of the agent's lists.
Security checks: no token in localStorage or sessionStorage (only PostHog keys) for manager, agent and admin; fc_session httpOnly, Secure, 8 h, not readable by document.cookie, removed on Sign out; every non-public route 401 NOT_AUTHENTICATED without a cookie (test_every_api_route_requires_login, every route in the OpenAPI schema is in the matrix); role matrix 3 roles x 38 routes; 40 malformed inputs (types, NoSQL operators, huge strings, 3000-deep JSON, binary/empty files, bad dates) never return 500, key ones return 422. Secrets: no .env tracked or in git history, both .env files and memory/test_credentials.md are gitignored, JWT_SECRET and the three seed passwords appear in 0 tracked files, 0 supervisor log files and 0 times in the served 4.7 MB frontend bundle; no password_hash or bcrypt hash in backend logs.
Money: grep for `float(`, float type hints, parseFloat, toFixed, Number( and division on amounts: none in backend money paths (the only float mentions are guards that reject floats); frontend `formatPaise` uses exact integer arithmetic on integer paise; promised amounts are sent as strings; the only toFixed is SVG coordinates in Sparkline.
UI (testing agent iteration_14 and iteration_15, see section 24): all pass after one fix.

## 24. Browser Verification
Step 2 (screenshot tool, headless Chromium):
- 1280 px: login, manager dashboard (7 links, role chip, Sign out all inside the capsule, no horizontal scroll), design-check page (15 chips, 3 button variants, 48 px heights).
- 1024 px: manager (longest nav) fits inside the capsule after tightening link padding and hiding the role chip below 1280 px; no horizontal scroll.
- 390 px: capsule shows logo, menu control and Sign out; menu opens (aria-expanded true), lists 7 links, closes after choosing a link and on Escape; login page has no horizontal scroll.
- Behaviour checked: unauthenticated /dashboard redirects to /login; agent opening /dashboard is sent to /borrowers; admin sees Dashboard, Borrowers, Exceptions, Audit, Admin; unknown URL shows 404 page with a working button; Sign out clears the preview role and returns to /login.
- Console: only the platform's PostHog "user agent looks like a bot" warnings (injected by the platform script in `index.html`); no application errors or failed requests.
- Not yet checked: 768 px, 1440 px, keyboard-only walkthrough, screen reader behaviour (planned for the Step 9 responsive pass).

**Step 4 (screenshot tool, headless Chromium, real login against the preview backend; plus the testing agent's independent run)**
- Login form: empty submit shows both inline errors; wrong password shows the ink error banner and re-enables the button; logged-out `/dashboard` redirects to `/login`.
- 1280 px landing and nav: Manager -> /dashboard, 7 links (Dashboard, Borrowers, Verification, Exceptions, Next steps, Cases, Audit), chip "Recovery Manager"; Agent -> /borrowers, 4 links (Borrowers, Verification, Next steps, Cases), chip "Recovery Agent"; Admin -> /dashboard, 5 links (Dashboard, Borrowers, Exceptions, Audit, Admin), chip "Operations / Admin".
- 390 px: same three link sets inside the menu; role shown as "Signed in as ..." (screenshot checked); no horizontal scroll.
- Agent typing /dashboard or /admin lands on /borrowers (tester also checked /audit and /reconciliation; a manager opening /admin is redirected); after Sign out every protected path returns to /login; reload keeps the session.
- Cookie in the browser: `httpOnly: true, secure: true, sameSite: None (edge rewrite), path /`; `document.cookie` does not contain `fc_session`; localStorage holds only the platform's PostHog key.
- Console: only the expected 401 responses for /auth/me when logged out and for the deliberate wrong password, plus the platform PostHog warnings; no application errors.
- Not covered: the transient "Signing in..." state (too short to capture; the button is disabled and shows a spinner in code), keyboard-only walkthrough, 768 px and 1440 px.

Step 5 browser checks (manager, then agent): list 5 rows + page 2, search, DPD, status-empty state, verification and agent filters, row click to 360, back, not-found state; 768 table uses compact columns (DPD days hidden below 1024); 390 uses stacked cards. A debounce race that reset pagination within 300 ms of mount was fixed.

Step 6 browser checks (real clicks, manager then agent): ran verification on each of the six Org A borrowers from the Verification screen; chips, reasons and the Pass/Fail rows matched the table above; the agent saw only BRW-001..003; an admin has no Verification nav and `/verification` redirects to the dashboard. Layouts at 1280, 768 and 390: no horizontal page scroll; at 390 the payments and the ten checks are stacked cards; at 768 the payments table scrolls by about 12 px inside its card (cosmetic). The Borrower 360 Verification panel shows the worst result, readable check names and an "Open payment checks" link.

Checkpoint 2 browser tests (real browser, manager, preview URL; failures simulated by intercepting the browser's own requests, no server data touched): borrower list API fails -> clear error message with Try again, no select, no payments table, no "no borrowers" text; Try again while still failing keeps the error; after recovery Try again loads the page. Verification API fails -> "Payments could not be loaded." with Try again, no table, no result panel, no overall chip; retry loads two payments. Run endpoint fails -> alert "Verification could not be run" and the existing results are unchanged. Loading state shows "Loading payments…" with no table. Empty state (no payments) shows the empty text, overall Unverified, "0 of 0 payments checked" and a disabled Run button. Success shows overall Verified and "1 of 1 payments checked". The Borrower 360 Verification panel for BRW-005 shows Duplicate, "2 of 2 payments have a verification result" and the readable failed-check names.

Step 7 browser checks (manager; preview URL): Run reconciliation produced 7 payments, 4 new exceptions; the list shows type and status chips and "₹500.00 (50,000 paise)"; each of the four detail pages was opened: ledger and source rows have identical top, height and width at 1280 (offsets 0 for all four rows on all four exceptions); the BRW-002 amount row is highlighted with "Differs" on both sides while reference, date and loan show "Matches"; BRW-001 shows Missing on the ledger side and Unmatched on the source side; at 390 the panels stack (ledger above source, both 350 px wide) and the list becomes cards, no horizontal page scroll anywhere. Resolve form validation messages and a disabled Assign button were checked. A successful resolve was only exercised through the API tests and a browser-intercepted response, so the live exceptions stay unresolved.

Step 10 browser checks (testing agent iteration_12, 13, 14, 15; Chromium on the preview URL; screenshots in /app/test_reports/step10_screens/, step10_final_screens/ and step10_focus_retest/): breakpoints 390, 768, 1280 and 1440 for 10 manager screens, admin Dashboard and Admin, agent Borrowers and Cases: scrollWidth equals innerWidth everywhere, header capsule fits, cards below 640 px. Keyboard-only agent path: Tab to email and password, Enter signs in, Tab to Verification, Enter, ArrowDown picks a borrower, Enter on Run gives 'Ran 1 check set: 1 Verified.'; visible 2 px ink (lime on the header) ring on every focused control after the filter fix; 390 menu opens with Enter, closes with Escape, focus returns. Forms: login inline errors and generic wrong-password message; resolve needs note and evidence; reason under 10 characters rejected; promise 0, -5, abc and past date rejected; past follow-up rejected (422); no stack traces. Empty states: borrowers search, audit 2030, recommendations filter with Clear filter, Org B cases. Roles: agent and admin redirects, cross-org and unassigned URLs show not found. Verification: success, payments error with working Try again, run error shown alone. Placeholder colour rgb(107,107,107) on all form fields. Console: zero application errors or warnings on every screen for every role (only the platform PostHog bot notice, deliberate 401/404/422 and intercepted 500s).

## 25. Deployment Status
Not deployed. Options and limits (answers from the platform support agent; items marked UNKNOWN could not be confirmed):

| Option | Detail |
|---|---|
| Emergent Publish (native) | Toolbar button "Publish" (then "Republish"); Manage Publishes panel; live at `<appname>.emergent.host`; first publish about 10-15 min; rollback about 2-3 min; replace/shutdown in the same panel |
| Save to GitHub | Exports code; secrets and DB URI are left out and must be recreated by hand |
| Vercel / other hosts | No documented flow; UNKNOWN. Not planned |

Cost / limits: hosting tiers per month (US pricing, credits): Starter 50, Launch 125, Grow 225, Scale 450, Elite 1,100 (yearly about 10x monthly). Starter guarantees 0.05 vCPU / 200 MB RAM, burst to 0.25 vCPU / 512 MB. At least 50 credits needed to start a deployment; 1 deployment at a time; up to 100 deployed apps per user. A free first deployment applies to Pro subscribers; a one-time 7-day trial exists on some accounts only; if credits do not cover the monthly price afterwards the live app is deleted (project kept). No documented DB size limit and no documented general free hosting tier (UNKNOWN). One custom domain per deployment, no wildcards.

Production database: first publish migrates preview data into a managed MongoDB Atlas instance; redeploys keep the same production DB and `MONGO_URL`; preview and production DBs are independent afterwards. This satisfies the "DB persists across redeploy" check in Part 2 section 33, to be proven with a row write/redeploy/read in Step 11.

What needs your approval or an account: (1) an Emergent account with enough credits and a plan that allows deploying (I will not publish without your explicit approval; the Publish action charges credits); (2) a custom domain only if you want one (you own it, plus DNS access); (3) production secrets (seed passwords, JWT secret) must be entered by you through the Secrets tab; (4) Postgres would need a Supabase or own-hosted database and its own account, which is NOT planned.

## 26. Known Bugs and Blockers
- B-001, B-002 (resolved in Step 1): see earlier notes.
- B-003 (resolved): auth approach decided by the user on 2026-12-06: custom JWT per the Build Book (D-004). The preview-role switch (B-006) stays until Step 4 replaces it.
- B-004 (resolved): design conflicts settled by the user: strictly follow design.md (D-005 confirmed).
- B-005 (resolved): time tracking dropped at the user's request; no minute estimates are reported any more.
- B-006 (resolved in Step 4): the preview role switch is gone; real sign-in replaced it. Old text: `AuthContext` was a frontend-only preview. The Login page offers three "Recovery Manager / Agent / Admin" buttons that only switch which navigation is shown (stored in `sessionStorage`). There is no server session, no data is behind any route, and the real sign-in replaces it in Step 4. It must be removed then.
- B-007 (open, minor): at 1024-1279 px the role chip is hidden (no room in the capsule). The role is shown from 1280 px and in the mobile menu only.
- B-008 (open, minor): `text-muted` #777777 on white is about 4.48:1 on white, just under the WCAG AA 4.5:1 limit for small text. It is used only for non-essential helper text per Build Book 11.8; revisit in the Step 9 accessibility pass.
- B-009 (note): `/design-check` is an unlinked QA page for tokens, buttons and chips. Decide at Step 11 whether to keep or remove it.
- B-010 (resolved): mongod crashed three times from open-file exhaustion when tests created and dropped many databases (see section 22). Rule for all later tests: one reusable `fc_test_*` database per worker; never create a database per test.
- B-014 (open): no database-level validators, foreign keys or append-only protection (see section 23, Checkpoint 1 review). Smallest safe correction if wanted later: add `$jsonSchema` validators for the money and enum fields and a restricted database user for the app without update/delete rights on `audit_logs`; not done because it is outside the Step 3 scope and Emergent's managed Mongo user setup is unknown.
- B-015 (open, cosmetic): template collection `status_checks` remains in the app database.
- B-016 (fixed in the review): README still said "Step 2"; updated.
- B-011 (resolved in Step 4): the admin reset now succeeds live (admin 200, agent and manager 403, no cookie 401).
- B-012 (open, minor): reset is not atomic (validated before any delete, but a database failure midway leaves partial data) and rewrites both demo organisations whoever asks; the audit row is written to both. Revisit at Step 4.
- B-013 (open, minor): `backend/.env` holds the preview seed passwords and is not listed in any .gitignore (it is untracked today). Check before any GitHub export.
- B-017 (open, accepted): JWTs are stateless, so Sign out clears the cookie but a copied token stays valid until it expires (8 h). A server-side revocation list or short-lived tokens with refresh would fix it; the Build Book's `/auth/refresh` is not built.
- B-018 (open, accepted): a per-email lock lets anyone lock a known account for 15 minutes with 5 bad passwords. Adding an IP + email throttle is the usual fix.
- B-019 (open, note): the preview edge sends the cookie as `SameSite=None; Partitioned` instead of Lax. The CSRF guard (`Sec-Fetch-Site`) plus disabled CORS credentials compensate; the guard also blocks `same-site`, so it must be revisited if the frontend and API ever sit on sibling subdomains.
- B-020 (open, minor): LOGOUT is audited from the verified token claims without re-checking the user row, and failed logins for unknown emails have no audit row (no organisation to attach to).
- B-021 (open, minor): after login the app always goes to the role's home page; it ignores the page the user originally asked for. The 7-link manager header at 1280 px has little spare room.
- Security audit (read-only, run on the preview because nothing is published; verdict CONDITIONAL PASS, no Critical or High): SEC-001 MEDIUM seed reset deletes both demo organisations and is not atomic (keep DEMO_MODE off outside demos; transaction or scope to caller's organisation). SEC-002 MEDIUM `.env` files are not in `.gitignore` (never committed, but `git add .` would). SEC-003 LOW logout does not revoke the 8 h token (same as B-017). SEC-004 LOW CSRF guard relies only on `Sec-Fetch-Site`; browsers without it are not blocked. Hardening: no global or per-IP login throttle (bcrypt CPU cost), no CSP/HSTS/X-Content-Type-Options/X-Frame-Options headers, audit immutability only in app code, /docs and /openapi.json enabled in the backend. Not yet fixed; waiting for the user's decision.
- Dev-server note: after many new files were written at once, the CRA dev server served CSS without the new utilities until it was restarted once. Restart the frontend if styles look missing.

Step 5 known limits: list filtering and pagination run in Python over at most 5000 borrowers (fine for the synthetic demo, must move into Mongo queries before real volumes); the 768 px table is compact, names may wrap to two lines. Security findings SEC-001 to SEC-004 are still open.

- B-021 (open, note): `verified_at` and the audit timestamp use the real clock, while freshness and the "synced" labels use the demo clock (DEMO_NOW 2026-12-05T10:00Z). Real time keeps re-runs ordered; in demo mode "Checked" can look later than the demo "now". Decide at Step 11 whether to freeze it.
- B-022 (open, accepted, now measured): imports run as a FastAPI background task in the API process. A restart after completion loses nothing; a hard kill mid-import leaves the job RUNNING with zero counts and the same Idempotency-Key keeps returning it. Recovery: re-submit the file under a new key (already stored rows count as duplicates). A cheap later fix is to mark stale QUEUED/RUNNING jobs FAILED on start-up and write counts as the job progresses.
- B-023 (open, minor): `load_context` loads up to 500 other payments per verified payment (fine for the demo, linear in volume). Import UI is not built (API only); the Admin screen in Step 10 gets it.
- B-024 (note): the full backend suite calls the live admin reset (via `test_step4_live_auth`), so running it wipes verification records from the preview database; re-run verification afterwards to repopulate the screens.

- B-025 (deferred by the user, 2026-12-06): clickable table rows have no keyboard handler (the first cell is already a real link or button, so keyboard use works); and the linter's 102 style and modernisation findings (`Optional[x]`, `datetime.UTC`, import order and similar; no behaviour, security or build errors). Not worth the credits now.
- B-026 (fixed at Checkpoint 2): the Verification page showed only its heading when the borrower list failed to load; it now shows an error and Try again. The borrower-level overall status no longer ignores never-run payments (D-030).

- SEC-005 (low, open, from the Step 6 audit): upload size and JSON depth limits apply after the body is read; deeply nested JSON can give a 500; verification runs are not capped per request. SEC-006 (low, open): no CSP, X-Content-Type-Options, X-Frame-Options or HSTS headers. SEC-001 to SEC-006 await an explicit go-ahead.
- B-027 (open): an exception stays open after its condition disappears (for example the lender later posts the payment) until a person resolves it; the next run does not auto-close it. Summaries are stored when the exception opens, so exceptions opened before the paise-grouping fix show "50000 paise".
- B-028 (note): the Assign button stays enabled for the current assignee (a no-op reassign writes an extra audit row). The table at 1280 is dense but readable.
- B-029 (note): `fee_paise` and `EMI_MULTIPLES` are the only lender rules supported; real allocation (principal, interest, fee split) needs lender rule data that the MVP does not have.

B-029: the live-state test files need primed, fresh live data and fail when the reset tests run first in the same run; the isolated tests are the regression gate. B-030: escalate and the activity timestamp offset are not atomic under truly simultaneous requests (low risk). B-031: cases with no follow-up date sort first; recommendations list does not group nulls. B-032: follow-up and promise date use native inputs, not the shadcn date picker. B-033: releasing a HOLD (manager approval) permits logging contact even though the ledger gap or exception is still open; this follows the Step 8 brief but needs the user's confirmation (D-035).

B-034: audit and verification timestamps use the real wall clock while recommendations, activities and the KPI month use the fixed demo clock, so the newest verification can look later than the demo 'now'. B-035: the audit and promise date fields use the native date input, not the shadcn calendar. B-036: the 18 SEED_RESET rows written to organisation B before Step 9 still store the organisation A admin id; reading them returns System, so the id is no longer visible, but the stored rows cannot be edited (append-only). B-037: the Admin screen is still a placeholder (Step 10 or later).

Step 10 fixes and findings:
- B-039 (fixed): placeholders without an explicit class rendered Tailwind's #9ca3af (2.54:1) because preflight's `input::placeholder, textarea::placeholder` beat the bare `::placeholder` rule on specificity. Fix: same selector in index.css @layer base (wins by order). Verified iteration_14.
- B-040 (fixed): borrower filter selects had an invisible keyboard focus ring; the PILL class contained `focus-visible:outline-none`, overriding the global ink ring. Fix: removed it (BorrowerFilters.jsx line 6). Verified iteration_15.
- B-041 (fixed, test gap): test G skipped the reconciliation list and the Org B case checks (see section 23e). No product bug was found by the stricter test.
- Fixed earlier in Step 10 (iteration_12, verified iteration_13): stale run summary shown with the run error; ConfirmDialog focus on open and return; past follow-up accepted (now 422); ADMIN could act on cases and recommendations (now 403 and redirected); filtered-empty recommendations copy; outdated Admin placeholder copy.
- B-042 (open, design question): at 768 px the Exceptions and Borrowers tables scroll sideways inside their card (no page scroll); the Difference, Status and action columns need a sideways scroll. Options: cards up to 768 px or fewer columns at that width. Waiting for the user.
- B-038 (note): tests/step10_*.py are testing-agent scratch scripts with hard-coded preview URLs; not part of the pytest suite.
- Still open from earlier: B-022 (interrupted import not closed automatically), B-034 (mixed demo and wall clocks), SEC-001 to SEC-006 (await go-ahead).

## 27. Deferred Features
Borrower portal, AI/NLP assistant and call transcription, predictive analytics, live lender/gateway integrations, scheduled syncs, mobile app, email/chat notifications, Postgres, Prometheus/Grafana, consent records, malware scanning of uploads.

## 28. Remaining Time
Time tracking is off at the user's request. Not reported.

## 29. Next Action
Step 10 complete: A-J pass, role matrix passes, console clean (sections 23e, 24, 26). Step 11 (deployment) must not start without the user's approval. Previous text: After import: Checkpoint 2 items re-verified (section 23d). Project is at CHECKPOINT 3 with Step 10 started but not closed (T10.1-T10.3 IN PROGRESS; open defect from iteration_13: placeholder colour #9ca3af). Wait for the user's decision. Earlier text: Step 9 (dashboard, audit, states, responsive and accessibility pass) is complete and tested; CHECKPOINT 3 is open and Step 10 must not start without the user's approval. Step 8 (recommendations and recovery workflow) is complete and tested. Step 9 is next; do not start it without the user's prompt. Step 6 finalised after the Checkpoint 2 review (overall status rule, error state, safe tests, durability test). Checkpoint 2 was approved. Step 7 (reconciliation and exceptions) is complete and tested; do not start Step 8 until the user sends the prompt. Checkpoint 3 follows Step 9.

## 30. Decision History
| ID | Date | Decision | Reason |
|---|---|---|---|
| D-001 | 2026-12-06 | Database: MongoDB 7 via Motor. Postgres not used. | Platform confirmed: built-in DB is MongoDB; preview has no Postgres (`psql`/`postgres` binaries absent, no psycopg/asyncpg/SQLAlchemy installed); Postgres would require a Supabase or self-hosted account. Schema keeps the Build Book meaning (paise integers, append-only records, unique keys). Tenant isolation, which the book would back with Postgres RLS, is enforced in the repository layer and tested (tests G). Limitation recorded. |
| D-002 | 2026-12-06 | Money = integer paise (int64, `*_paise`). Not DECIMAL. | Exact, portable, no float risk; Python `Decimal` only to parse input strings; a grep for `float(` in money paths is part of the failure-recovery loop. Never mix with DECIMAL. |
| D-003 | 2026-12-06 | IDs are UUID strings (`id`); Mongo `_id` never returned. | Matches book "internal UUIDs"; avoids ObjectId serialisation. |
| D-004 | 2026-12-06 | RESOLVED by the user: custom auth per the Build Book (bcrypt, JWT in an httpOnly cookie, seeded demo users per role and organisation, passwords from env). Emergent-managed Clerk is not used. | User decision after Checkpoint 1. Implemented in Step 4; `JWT_SECRET` will be added then. |
| D-005 | 2026-12-06 | Design conflicts resolved to the Build Book/design.md: no sidebar (header capsule navigation); failures shown in ink, no red. | design.md is the authority (global rule 4: do not invent style). The earlier approved plan said sidebar and red; tell me if you want those instead, and design.md would have to change first. |
| D-006 | 2026-12-06 | Routes live under `/api/v1/...` (health at `/api/health`); entry file stays `backend/server.py`. | Platform ingress sends only `/api/*` to port 8001; supervisor starts `server:app`. |
| D-007 | 2026-12-06 | Frontend stays JavaScript (CRA/CRACO), not TypeScript/Vite. | Platform template; changing the toolchain adds risk without helping the checkpoints. |
| D-008 | 2026-12-06 | Env names `MONGO_URL`/`DB_NAME` replace the book's `DB_URL`. | Platform-protected variables; must not be renamed. |
| D-009 | 2026-12-06 | Header/nav: ink capsule only, no sidebar; no red anywhere; failures use ink chips. Confirmed by the user ("strictly stick to design.md"). | Closes D-005. |
| D-010 | 2026-12-06 | Navigation labels shortened to fit the capsule at 1024 px: "Exceptions" (page: Reconciliation and exceptions) and "Next steps" (page: Recommendations); "Verification", "Cases", "Audit", "Admin" unchanged. | Seven full labels overflowed the capsule at 1024-1280 px. design.md fixes the capsule pattern but not link names. |
| D-011 | 2026-12-06 | UNVERIFIED and INSUFFICIENT_EVIDENCE chips use ink text with a grey dot, not muted-grey text. | Build Book 11.5 says muted text; design.md section 14 requires AA contrast, and #777 on #F4F4F4 is below 4.5:1. Same colours, only text colour changes. |
| D-012 | 2026-12-06 | Added type-scale and control tokens (display, h2, h3, label, numeric, line-heights, `--radius-control`, `--control-height`) to design-tokens.css. | They come from design.md section 3 / Build Book 11.2 and 11.6 so no size is hard-coded elsewhere. |
| D-013 | 2026-12-06 | Time estimates dropped. | User instruction. |
| D-014 | 2026-12-06 | 17th collection `ledger_entries` added to the 16 tables. | Seed spec 15.3 requires lender-ledger rows (UTR, amount, posted date) and reconciliation reads them; none of the 16 tables can hold them without overloading `reconciliation_records`. |
| D-015 | 2026-12-06 | `users.email` has a global unique index (not prefixed with organization_id). Organizations and roles are tenant-free. | Login must find a user by email before any tenant context exists. All other business indexes start with organization_id (tested). |
| D-016 | 2026-12-06 | Audit stages = the 8 canonical workflow names plus `ACCESS` (sign-in/out) and `ADMIN` (administration, seed reset); `log_event` rejects anything else. Events take the organisation from the actor, never from arguments. | Build Book 4.1 fixes the workflow names; auth and admin events have no workflow stage. |
| D-017 | 2026-12-06 | Engines will use `config.DEMO_NOW` as "now" in demo mode (freshness, DPD, staleness). | Seed timestamps are relative to a fixed constant; real wall-clock time would make every source stale after a day. To be wired in Step 6. |
| D-018 | 2026-12-06 | Seed reset deletes only rows of the two demo organisations and never touches `audit_logs`; the reset also writes an audit row in each demo organisation. | Append-only audit must survive resets; a destructive operation stays narrowly filtered, admin-only and demo-mode-only. |
| D-019 | 2026-12-06 | Password hashes: bcrypt with per-user random salt; a reset reuses the stored hash when the env password still verifies. | Keeps reseeding deterministic without weakening hashing with a fixed salt. |
| D-020 | 2026-12-06 | Until Step 4, `current_user` always raises 401. | No unauthenticated destructive endpoint; the auth choice is the user's. |
| D-021 | 2026-12-06 | Login lock: 5 consecutive failures lock an email for 15 minutes; applies to unknown emails identically; counter stored in tenant-free `login_attempts`. | Spec asks for rate-limit or lock after 5 failures; identical treatment avoids account enumeration. DoS risk accepted (B-018). |
| D-022 | 2026-12-06 | Role and organisation are re-read from the users collection on every request; the JWT carries only identity and expiry in practice. | Deactivation and role changes apply immediately; a forged claim cannot elevate. |
| D-023 | 2026-12-06 | Added a `Sec-Fetch-Site` cross-site write guard and disabled CORS credentials while CORS_ORIGINS is `*`. | The preview edge rewrites the cookie to SameSite=None, removing the Lax protection the app asked for. |
| D-024 | 2026-12-06 | Minimal `GET /api/v1/borrowers` and `/borrowers/{id}` built in Step 4. | The required tenant and agent-scope tests need a real endpoint; Step 5 extends it. |
| D-025 | 2026-12-06 | No `/auth/refresh`; single 8 h session. | Not in the Step 4 spec; revisit with B-017. |
| D-027 | 2026-12-06 | VERIFIED means "all ten source-side checks passed"; ledger agreement is reconciliation (Step 7). | Keeps Module A and Module B separate as in the Build Book; the verification screen says so in every VERIFIED explanation. |
| D-028 | 2026-12-06 | Bad-UTR records are stored and verified FAILED, not rejected at import. | Import rejects only malformed records (schema, amount, timestamp); a wrong reference is a business finding that must appear in the audit trail. |
| D-029 | 2026-12-06 | Sample-file imports never update `last_sync_at` and are refused for non-simulated sources. | A file upload must not make a source look fresh or pass as a real feed. |
| D-030 | 2026-12-06 | Borrower overall verification status is the highest-precedence latest status across all payments, never-run payments counting as UNVERIFIED (section 12). | User decision at Checkpoint 2: a VERIFIED payment must never hide an unresolved or unchecked one. |
| D-031 | 2026-12-06 | Destructive or live-database tests are not run against the demo database; the isolated `fc_test_*` database is used and the live database is fingerprinted before and after. | User decision at Checkpoint 2. |
| D-032 | 2026-12-06 | A duplicate payment record raises DUPLICATE_REFERENCE on the copy only and is never counted twice; the canonical payment is the earliest. | Gives exactly one exception per duplicate and matches "no extra payment row". |
| D-033 | 2026-12-06 | Allocation stays PROVISIONAL (no exception) when no lender rule data exists; ALLOCATION_UNKNOWN only when rule data exists and cannot split the payment. | Otherwise every seeded payment would raise an exception for data the lender never supplied. |
| D-034 | 2026-12-06 | A manager override can never turn a result into PROCEED, only into another non-PROCEED action, and only for rule 1-4 outcomes, with a written reason of 10+ characters. | Keeps the acceptance rule that PROCEED is impossible while any blocking condition exists. |
| D-035 | 2026-12-06 | CALL and VISIT can be logged only for an approved PROCEED or a manager-released HOLD; notes, promises and escalation are always allowed. | Gives HOLD release a defined effect and enforces verification-first at the point of contact. Open for user confirmation. |
| D-036 | 2026-12-06 | Rule 9 (DPD 0) has no enum value, so it is WAIT with reason ACCOUNT_CURRENT. | The seven required output values do not include a no-action value. |
| D-037 | 2026-12-06 | Approvals are an append-only `recommendation_decisions` collection, unique per recommendation. | `recovery_recommendations` is append-only, so approval state cannot be stored on it. |
| D-038 | 2026-12-06 | The muted text token changed from `#777777` to `#6b6b6b` in design-tokens.css. | `#777777` is 4.48:1 on white and about 4.1:1 on the soft surface, below the 4.5:1 you asked for in Step 9. It remains the single place colours are defined. |
| D-039 | 2026-12-06 | The dashboard has exactly three KPI cards; percentage chips and sparklines are drawn only from real prior values and 2+ real points. | No fake trends (design.md). Today only the verified card has a sparkline and no card has a chip. |
| D-040 | 2026-12-06 | `GET /api/v1/auth/session` returns 200 with `user: null` when signed out; the app uses it at start-up. `/auth/me` is unchanged. | Avoids a 401 console error on every login page visit. |
| D-041 | 2026-12-06 | Audit rows whose actor is not in the reader's organisation are shown as System with no foreign ids; the actor filter treats unknown ids as System. | Stops one lender seeing another lender's user ids (found by the testing agent). |
| D-026 | 2026-12-06 | Other-organisation and unassigned records return 404, not 403. | Does not reveal that a record exists. |
