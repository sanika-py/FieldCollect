# FieldCollect Project Brain

Last updated: Step 2 (application foundation). Synthetic data only. Source documents: `design.md` (Payline reference), FieldCollect Build Book (Parts 1 and 2, 47 pages).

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
| Auth | OPEN DECISION (see section 30, D-004) | Build Book: JWT in httpOnly cookie + bcrypt, seeded demo users. Earlier approved plan: Emergent-managed Clerk. Decide before Step 4. |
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

Mongo enforcement: unique compound indexes created at startup; every index starts with `organization_id`; extra indexes borrowers(assigned_agent_id), loan_accounts(borrower_id, dpd_bucket), payment_transactions(loan_ref_reported, txn_at), audit_logs(entity_id, at). Append-only is enforced in the repository layer (no update/delete functions exposed for those collections). Platform deviations: none in meaning; ObjectId `_id` is never returned (UUID `id` is the public key, `_id` excluded in all projections).

## 11. API Contracts
Build Book Part 1 section 7 (base `/api/v1`; health unversioned at `/api/health`). Status of every endpoint: NOT IMPLEMENTED (Step 1). Mark IMPLEMENTED / TESTED here as built.

Groups: `/auth/{login,refresh,logout,me}`; `/users`, `/roles`; `/borrowers`, `/borrowers/{id}`; `/loans`, `/loans/{id}`, `/borrowers/{id}/loans`; `/imports`, `/imports/{id}`; `/transactions`, `/transactions/{id}`; `/verification/run`, `/verification/{id}`, `/borrowers/{id}/verification`; `/reconciliation/run`, `/reconciliation`, `/reconciliation/{id}`; `/exceptions`, `/exceptions/{id}`, `/exceptions/{id}/assign`, `/exceptions/{id}/resolve`; `/recovery/cases`, `/recovery/recommendations`, `/recovery/recommendations/{id}/approve`, `/recovery/activities`; `/dashboard/summary`; `/audit-logs`, `/audit-logs/{entity_id}`; `/reports/overview` (`?format=csv`); `/admin/seed/reset` (admin, DEMO_MODE only); `GET /api/health` (public).

Rules: errors `{ "error": { "code", "message" } }`; pagination/sorting/filtering on lists; imports return 202 + job id; idempotency keys on imports and approvals; login/imports rate limited; correlation ID per request.

## 12. Verification Workflow
Statuses (8, fixed): VERIFIED, PENDING_CONFIRMATION, MISMATCH, DUPLICATE, FAILED, STALE_DATA, MANUAL_REVIEW, UNVERIFIED.

Module A, per transaction (10 checks, each a pure function, unit-testable): 1 load txn/source/borrower/loan; 2 normalise (trim, uppercase UTR, amount to paise, timestamp to UTC); 3 UTR format for the mode; 4 source registered/active/authorised (source down -> UNVERIFIED); 5 source status (pending -> PENDING_CONFIRMATION; failed/reversed -> FAILED); 6 duplicate on (source, UTR) and same amount+loan within 24h with a different UTR (-> DUPLICATE or MANUAL_REVIEW); 7 loan and borrower reference match; 8 freshness (source sync older than threshold, default 24h -> STALE_DATA); 9 evidence sufficiency (reference + status + timestamp present); 10 emit result with every check listed and write audit.

Precedence when several apply (highest wins): FAILED > DUPLICATE > MISMATCH > STALE_DATA > UNVERIFIED > PENDING_CONFIRMATION > MANUAL_REVIEW > VERIFIED. VERIFIED requires every check to pass.

Response body: `verification_id, txn_id, status, checks[{name,passed,detail}], failed_checks[], source_refs[], verified_at, explanation`. Records are never overwritten; a re-run appends a new record.

## 13. Reconciliation Rules
Module B, per loan: 11 find ledger entry by UTR, else by (date +/- 1 day, amount); 12 compare amounts, any paise difference -> MISMATCH with exact `diff_paise`; 13 check allocation (instalment, principal/interest/fee split) from lender rules if present, otherwise mark balance "provisional"; 14 check reversals and fees; 15 compare source-reported vs lender-confirmed balance; 16 emit reconciliation record and exception class, write audit.

Exception classes: PAYMENT_NOT_IN_LEDGER, AMOUNT_DIFFERENCE, DUPLICATE_REFERENCE, STALE_SOURCE, SOURCE_UNAVAILABLE, ALLOCATION_UNKNOWN. States: OPEN -> ASSIGNED -> RESOLVED; resolve requires `resolution_note` and `evidence_refs[]` (both mandatory); one open exception per (loan, txn, type).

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

Each recommendation stores reason_codes[], evidence rows, source records considered, data freshness, rule_version, unresolved discrepancies, change_conditions[], approver. PROCEED cannot be produced while rules 1-7 match. A manager override needs a written reason and is audited. `priority_score` (DPD bucket, overdue amount, days since last contact) orders the worklist among PROCEED accounts only. AI may never decide; no LLM calls in the MVP.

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

## 17. Security and Permissions
Role matrix: admin only for user management and seed reset; manager for approvals and dashboard; agent only for assigned borrowers and own cases; no auth -> 401; any role gets 404 for another organisation's records. Server-side checks on every route. No token in localStorage if cookie auth is used; cookie httpOnly; passwords never in responses or logs; PAN/Aadhaar/phone masked to last 4. Malware scanning of uploads deferred (limitation). Retention policy to be described in README.

## 18. Directory Structure
Actual tree after Step 2 (only folders that are used):
```
/app/backend/server.py                      imports app.main (supervisor runs server:app)
/app/backend/app/main.py                    FastAPI app, CORS, GET /api/health
/app/backend/app/core/{config.py,database.py}
/app/frontend/src/styles/design-tokens.css  ONLY token source
/app/frontend/src/index.css                 base styles that read the tokens
/app/frontend/tailwind.config.js            maps Tailwind names to var(--token)
/app/frontend/src/App.js                    routes + role guards
/app/frontend/src/components/layout/        AppShell, AppHeader, NavLinks, BrandMark, DemoBanner, RoleGuard
/app/frontend/src/components/common/        PillButton, StatusChip, StubPage
/app/frontend/src/pages/                    Login, Dashboard, Borrowers, Verification, Reconciliation, Recommendations, Cases, Audit, Admin, NotFound, DesignCheck
/app/frontend/src/{context/AuthContext.jsx, services/api.js, hooks/useHealth.js, utils/navigation.js, constants/testIds/{auth,shell,index}.js}
/app/{brain.md,TASKS.md,README.md,.env.example}
```
Not created yet (created when used): models, schemas, services, verification, reconciliation, recommendations, integrations, recovery, audit, database/seed, docs/, backend/tests.

## 19. Environment Variables
Names only. Actual names differ from the Build Book where the platform requires it (D-008).
- Backend, platform-provided and protected: `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS`.
- Backend, added in Step 2 (no defaults in code; the app fails fast if missing): `FRESHNESS_HOURS` (24), `DEMO_MODE` (true).
- Backend, listed in `.env.example` but not yet used: `JWT_SECRET`, `SEED_PASSWORD_MANAGER`, `SEED_PASSWORD_AGENT`, `SEED_PASSWORD_ADMIN` (arrive with Steps 3-4; depend on the auth decision).
- Frontend, platform-provided: `REACT_APP_BACKEND_URL`.
- The Step 2 prompt lists `DB_URL`; the platform's protected names `MONGO_URL` and `DB_NAME` are used instead, so `.env.example` lists those two.
- Production: `FRESHNESS_HOURS` and `DEMO_MODE` must be added in Publish > Secrets before the first publish, otherwise the backend will not start (Step 11 item).

## 20. Task Status
Mirrors `TASKS.md`. 6 of 35 VERIFIED (T1.1-T1.3, T2.1-T2.3). Next: Step 3 (T3.1-T3.3, Checkpoint 1).

## 21. Files Created and Modified
Step 1: created `/app/brain.md`, `/app/TASKS.md`.

Step 2 created:
- Backend: `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/core/__init__.py`, `backend/app/core/config.py`, `backend/app/core/database.py`.
- Backend modified: `backend/server.py` (template status-check routes removed; now imports `app.main`), `backend/.env` (added `FRESHNESS_HOURS`, `DEMO_MODE`).
- Frontend created: `src/styles/design-tokens.css`, `src/context/AuthContext.jsx`, `src/services/api.js`, `src/hooks/useHealth.js`, `src/utils/navigation.js`, `src/constants/testIds/shell.js`, `src/components/common/{PillButton,StatusChip,StubPage}.jsx`, `src/components/layout/{AppShell,AppHeader,NavLinks,BrandMark,DemoBanner,RoleGuard}.jsx`, `src/pages/{Login,Dashboard,Borrowers,Verification,Reconciliation,Recommendations,Cases,Audit,Admin,NotFound,DesignCheck}.jsx`.
- Frontend modified: `src/App.js` (template splash replaced by routes), `src/index.js` (imports tokens), `src/index.css` (template colour variables replaced by token-based base styles), `src/constants/testIds/index.js`, `tailwind.config.js`, `public/index.html` (title, description, Inter 400/500/600; the platform's own scripts left untouched).
- Frontend deleted: `src/App.css`, `src/constants/testIds/home.js` (template leftovers).
- Root: `.env.example`, `README.md` (replaced the one-line placeholder).

## 22. Commands Executed
Step 1: read-only checks (see earlier entry).

Step 2:
- `curl -s -i $REACT_APP_BACKEND_URL/api/health`
- `python3` negative test of `db_state()` against an unreachable Mongo address.
- `grep` checks for hex/rgb/hsl literals, gradients and `float(` outside the allowed places.
- `npx tailwindcss -c tailwind.config.js -i src/index.css -o /tmp/fc/out.css` to confirm the utilities generate.
- `sudo supervisorctl restart frontend` once: the dev server had cached stale CSS after the first compile (only the compile errors from the in-progress file writes were seen before).
- Playwright runs through the screenshot tool at 1280, 1024 and 390 px.

## 23. Test Results
Step 2 (real output):
```
GET /api/health (preview URL) -> HTTP/2 200  {"status":"ok","db":"connected","version":"0.1.0"}
db_state() with unreachable Mongo -> "unavailable"   (health would return status "degraded")
grep hex/rgb/hsl outside design-tokens.css (src, tailwind.config.js, index.html; excluding the untouched shadcn ui folder) -> no matches
grep "gradient" in src (excluding ui folder) -> no matches
grep "float(" in backend/app -> no matches
```
Browser-measured values (computed styles):
```
capsule: background rgb(21,21,21) = #151515, border-radius 999px, shadow 0 4px 18px rgba(20,20,20,.06) = --shadow-nav
Sign out: border rgb(168,217,54) = #a8d936, height 48px
active nav link: rgb(168,217,54); banner background rgb(244,244,244) = #f4f4f4
lime chip dot rgb(168,217,54); pending dot rgb(243,154,50); unverified dot rgb(119,119,119)
chip colours: verified bg rgb(234,245,208) text #151515; mismatch bg #151515 text white; proceed bg #a8d936
container width at 1280: 1152 px capsule inside a 1280 main (gutter 64 px = clamp(20px,5vw,80px))
```
There are no automated unit tests yet (Step 2 requires none). Nothing here is a pytest result.

## 24. Browser Verification
Step 2 (screenshot tool, headless Chromium):
- 1280 px: login, manager dashboard (7 links, role chip, Sign out all inside the capsule, no horizontal scroll), design-check page (15 chips, 3 button variants, 48 px heights).
- 1024 px: manager (longest nav) fits inside the capsule after tightening link padding and hiding the role chip below 1280 px; no horizontal scroll.
- 390 px: capsule shows logo, menu control and Sign out; menu opens (aria-expanded true), lists 7 links, closes after choosing a link and on Escape; login page has no horizontal scroll.
- Behaviour checked: unauthenticated /dashboard redirects to /login; agent opening /dashboard is sent to /borrowers; admin sees Dashboard, Borrowers, Exceptions, Audit, Admin; unknown URL shows 404 page with a working button; Sign out clears the preview role and returns to /login.
- Console: only the platform's PostHog "user agent looks like a bot" warnings (injected by the platform script in `index.html`); no application errors or failed requests.
- Not yet checked: 768 px, 1440 px, keyboard-only walkthrough, screen reader behaviour (planned for the Step 9 responsive pass).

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
- B-003 (open): auth approach. The user will decide before Step 4 (D-004). Until then the header uses a clearly labelled preview-role switch (see B-006).
- B-004 (resolved): design conflicts settled by the user: strictly follow design.md (D-005 confirmed).
- B-005 (resolved): time tracking dropped at the user's request; no minute estimates are reported any more.
- B-006 (open, by design until Step 4): `AuthContext` is a frontend-only preview. The Login page offers three "Recovery Manager / Agent / Admin" buttons that only switch which navigation is shown (stored in `sessionStorage`). There is no server session, no data is behind any route, and the real sign-in replaces it in Step 4. It must be removed then.
- B-007 (open, minor): at 1024-1279 px the role chip is hidden (no room in the capsule). The role is shown from 1280 px and in the mobile menu only.
- B-008 (open, minor): `text-muted` #777777 on white is about 4.48:1 on white, just under the WCAG AA 4.5:1 limit for small text. It is used only for non-essential helper text per Build Book 11.8; revisit in the Step 9 accessibility pass.
- B-009 (note): `/design-check` is an unlinked QA page for tokens, buttons and chips. Decide at Step 11 whether to keep or remove it.
- Dev-server note: after many new files were written at once, the CRA dev server served CSS without the new utilities until it was restarted once. Restart the frontend if styles look missing.

## 27. Deferred Features
Borrower portal, AI/NLP assistant and call transcription, predictive analytics, live lender/gateway integrations, scheduled syncs, mobile app, email/chat notifications, Postgres, Prometheus/Grafana, consent records, malware scanning of uploads.

## 28. Remaining Time
Time tracking is off at the user's request. Not reported.

## 29. Next Action
Await Step 3 (database models, money utils, audit logger, seed; Checkpoint 1 after it). Auth decision (D-004) is needed before Step 4.

## 30. Decision History
| ID | Date | Decision | Reason |
|---|---|---|---|
| D-001 | 2026-12-06 | Database: MongoDB 7 via Motor. Postgres not used. | Platform confirmed: built-in DB is MongoDB; preview has no Postgres (`psql`/`postgres` binaries absent, no psycopg/asyncpg/SQLAlchemy installed); Postgres would require a Supabase or self-hosted account. Schema keeps the Build Book meaning (paise integers, append-only records, unique keys). Tenant isolation, which the book would back with Postgres RLS, is enforced in the repository layer and tested (tests G). Limitation recorded. |
| D-002 | 2026-12-06 | Money = integer paise (int64, `*_paise`). Not DECIMAL. | Exact, portable, no float risk; Python `Decimal` only to parse input strings; a grep for `float(` in money paths is part of the failure-recovery loop. Never mix with DECIMAL. |
| D-003 | 2026-12-06 | IDs are UUID strings (`id`); Mongo `_id` never returned. | Matches book "internal UUIDs"; avoids ObjectId serialisation. |
| D-004 | 2026-12-06 | OPEN: auth. Recommendation: custom auth per Build Book (bcrypt, JWT in httpOnly cookie, seeded demo users per role and org, passwords from env) | Build Book tests need deterministic users in two organisations (manager@demo.fieldcollect etc.), which are not deliverable mailboxes, so a hosted email/Google sign-in cannot create them. Counter-point: the earlier approved plan used Emergent-managed Clerk (sanikachougule18@gmail.com as Admin) and my platform rules prefer it for new auth; the support agent could not confirm Clerk in the documentation and found no documentation for custom JWT, though a standard FastAPI backend should deploy normally. Needs your choice before Step 4. |
| D-005 | 2026-12-06 | Design conflicts resolved to the Build Book/design.md: no sidebar (header capsule navigation); failures shown in ink, no red. | design.md is the authority (global rule 4: do not invent style). The earlier approved plan said sidebar and red; tell me if you want those instead, and design.md would have to change first. |
| D-006 | 2026-12-06 | Routes live under `/api/v1/...` (health at `/api/health`); entry file stays `backend/server.py`. | Platform ingress sends only `/api/*` to port 8001; supervisor starts `server:app`. |
| D-007 | 2026-12-06 | Frontend stays JavaScript (CRA/CRACO), not TypeScript/Vite. | Platform template; changing the toolchain adds risk without helping the checkpoints. |
| D-008 | 2026-12-06 | Env names `MONGO_URL`/`DB_NAME` replace the book's `DB_URL`. | Platform-protected variables; must not be renamed. |
| D-009 | 2026-12-06 | Header/nav: ink capsule only, no sidebar; no red anywhere; failures use ink chips. Confirmed by the user ("strictly stick to design.md"). | Closes D-005. |
| D-010 | 2026-12-06 | Navigation labels shortened to fit the capsule at 1024 px: "Exceptions" (page: Reconciliation and exceptions) and "Next steps" (page: Recommendations); "Verification", "Cases", "Audit", "Admin" unchanged. | Seven full labels overflowed the capsule at 1024-1280 px. design.md fixes the capsule pattern but not link names. |
| D-011 | 2026-12-06 | UNVERIFIED and INSUFFICIENT_EVIDENCE chips use ink text with a grey dot, not muted-grey text. | Build Book 11.5 says muted text; design.md section 14 requires AA contrast, and #777 on #F4F4F4 is below 4.5:1. Same colours, only text colour changes. |
| D-012 | 2026-12-06 | Added type-scale and control tokens (display, h2, h3, label, numeric, line-heights, `--radius-control`, `--control-height`) to design-tokens.css. | They come from design.md section 3 / Build Book 11.2 and 11.6 so no size is hard-coded elsewhere. |
| D-013 | 2026-12-06 | Time estimates dropped. | User instruction. |
