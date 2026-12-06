# FieldCollect Task Tracker

| Task ID | Task | Priority | Status | Duration | Dependency |
|---|---|---|---|---|---|
| T1.1 | Read prompt, design.md, confirm stack, DB and money type | P0 | VERIFIED | 8 | - |
| T1.2 | Confirm deployment options | P1 | VERIFIED | 4 | T1.1 |
| T1.3 | Create brain.md and TASKS.md | P0 | VERIFIED | 8 | T1.1 |
| T2.1 | Scaffold app, install deps | P0 | VERIFIED | 10 | T1.3 |
| T2.2 | design-tokens.css and layout shell | P0 | VERIFIED | 10 | T2.1 |
| T2.3 | .env.example, README stub | P2 | VERIFIED | 5 | T2.1 |
| T3.1 | Models for all 16 tables | P0 | VERIFIED | 15 | T2.1 |
| T3.2 | Money utils, audit logger | P0 | VERIFIED | 10 | T3.1 |
| T3.3 | Seed script: 2 organizations, fixed demo set | P0 | VERIFIED | 15 | T3.1 |
| T4.1 | Login, hashing, JWT cookie | P0 | VERIFIED | 10 | T3.3 |
| T4.2 | Role guard, tenant and agent scoping | P0 | VERIFIED | 10 | T4.1 |
| T4.3 | Login UI, route guards | P1 | VERIFIED | 5 | T4.1 |
| T5.1 | Borrower and loan APIs | P0 | VERIFIED | 15 | T4.2 |
| T5.2 | Borrower list screen | P1 | VERIFIED | 10 | T5.1 |
| T5.3 | 360 profile screen | P1 | VERIFIED | 10 | T5.1 |
| T6.1 | Adapter, import jobs, idempotent import | P0 | VERIFIED | 12 | T3.3 |
| T6.2 | Normaliser and 10 checks | P0 | VERIFIED | 18 | T6.1 |
| T6.3 | Verification API and UI | P0 | VERIFIED | 12 | T6.2 |
| T6.4 | Verification audit events | P0 | VERIFIED | 8 | T6.2 |
| T7.1 | Matcher and diff engine | P0 | VERIFIED | 15 | T6.2 |
| T7.2 | Exceptions: classes, assign, resolve | P0 | VERIFIED | 10 | T7.1 |
| T7.3 | Reconciliation UI side by side | P1 | VERIFIED | 15 | T7.1 |
| T8.1 | Rule engine and precedence | P0 | VERIFIED | 12 | T7.1 |
| T8.2 | Cases, activities, follow-ups, approval | P1 | VERIFIED | 15 | T8.1 |
| T8.3 | Recommendation and case UI | P1 | VERIFIED | 8 | T8.1 |
| T9.1 | Dashboard from real queries | P1 | VERIFIED | 12 | T8.1 |
| T9.2 | Loading, empty, error states | P1 | VERIFIED | 10 | T9.1 |
| T9.3 | Responsive pass at 4 breakpoints | P1 | VERIFIED | 13 | T9.1 |
| T10.1 | Backend tests A-J | P0 | VERIFIED | 10 | T8.1 |
| T10.2 | RBAC, tenant and security checks | P0 | VERIFIED | 8 | T4.2 |
| T10.3 | Browser run, console check | P1 | VERIFIED | 7 | T9.3 |
| T11.1 | Prod config, secrets, seed | P0 | NOT STARTED | 8 | T10.3 |
| T11.2 | Deploy and live check | P0 | NOT STARTED | 12 | T11.1 |
| T12.1 | Run 3 scenarios live | P0 | NOT STARTED | 5 | T11.2 |
| T12.2 | Final docs, handover report | P1 | NOT STARTED | 5 | T12.1 |

## Status Definitions
NOT STARTED, IN PROGRESS, BLOCKED, VERIFIED (acceptance test actually passed), DEFERRED. (PARTIAL is no longer used.)

## Current Progress
31 of 35 tasks verified (T1.1-T10.3). T11-T12 NOT STARTED. Time tracking dropped at the user's request.

## Completed Tasks
- T1.1-T1.3 (Step 1): stack, DB, money type, deploy options, brain.md and TASKS.md recorded.
- T2.1: /api/health returns {"status":"ok","db":"connected","version":"0.1.0"} through the preview URL.
- T2.2: design-tokens.css is the only token source (grep found no hex/rgb/gradient elsewhere); shell, header, banner, PillButton, StatusChip checked in a real browser at 1280, 1024 and 390 px.
- T2.3: .env.example (names only) and README.md exist.

- T3.1: 17 collections (16 + ledger_entries), unique keys and org-prefixed indexes verified live.
- T3.2: money utils (31 tests) and append-only audit logger (only `log_event`) tested.
- T3.3 now VERIFIED (live admin reset 200 in Step 4). Earlier note: deterministic seed verified (Org A 6 + 6, Org B 1 + 1, two runs identical). The reset endpoint's guards and restore were proven only with a stubbed session; it has never run successfully through the live server because sign-in does not exist until Step 4. Becomes VERIFIED after a live admin call in Step 4.

- T4.1: custom JWT login/logout/me, bcrypt, httpOnly cookie, 5-failure lock, audit rows; 100 tests pass; testing agent iteration_2.json found no defects.
- T4.2: role guard, tenant scoping and agent scoping tested in the service layer and live (agent 404 on unassigned, Org A/B cross-reads 404).
- T4.3: login page (validation, error, loading) and route guards verified at 1280 and 390 px for all three roles.

- T5.1: GET /api/v1/borrowers (q, status, dpd_bucket, verification, agent, skip/limit) and GET /api/v1/borrowers/{id} 360 payload; tenant and agent scoping server-side; phone/PAN/Aadhaar masked; integer paise only. 106 backend tests pass; live suite 14/14 (iteration_3.json).
- T5.2: Borrowers list: search, four filters, table >=640px, stacked cards below, loading/empty/error states, pagination 5/page; checked at 1280, 768 and 390 with no horizontal page scroll.
- T5.3: Borrower 360 page: loans with separate source-reported and lender-confirmed balances (provisional label), EMI schedule, payments, verification, reconciliation, activity, recommendation, sources with last-sync and stale chip.

- T6.1: SourceAdapter + SampleFileAdapter (records marked simulated); POST /api/v1/imports (type, size, schema, Idempotency-Key, 202, background task); GET /imports/{id} with inserted/duplicate/rejected and reasons; raw_payload kept byte-for-byte; unique (org, source, txn_ref) and (org, idempotency_key).
- T6.2: normaliser (trim, uppercase UTR, Decimal to paise, UTC) and the 10 pure checks; 28 unit tests.
- T6.3: POST /verification/run, GET /verification/{id}, GET /borrowers/{id}/verification, GET /transactions; Verification screen with real Run button, payments table, checks table. Seeded results: BRW-001/002/003 VERIFIED, BRW-004 PENDING_CONFIRMATION, BRW-005 DUPLICATE (both payments), BRW-006 STALE_DATA, bad UTR FAILED.
- T6.4: every verification appends a verification_record and one audit VERIFY row (tested for each result). Backend suite 168 passed; testing agent iteration_4.json (158 + live 9/9, frontend all pass).

- Checkpoint 2 finalisation (2026-12-06): borrower overall status rule (never-run payments count as UNVERIFIED; highest precedence wins), Verification page error state with retry, isolated-database test run (120 passed, live demo DB fingerprint unchanged), background-import durability test, audit/duplicate/money evidence. Details in brain.md sections 12 and 23.

- T7.1: matcher (UTR EXACT, date within 1 day + amount FUZZY, else NONE) and pure reconciliation engine (paise diff = source minus ledger, duplicate copies counted once, reversals and failed payments count as 0 collected, pending deferred, allocation PROVISIONAL without lender rule data, source vs lender balance compared); append-only reconciliation records. 13 unit tests.
- T7.2: six exception classes, one open row per (loan, payment, type), GET /exceptions, assign, resolve (note and evidence required), all audited; agents get 403. Seeded: BRW-001 PAYMENT_NOT_IN_LEDGER, BRW-002 AMOUNT_DIFFERENCE 50000 paise, BRW-005 DUPLICATE_REFERENCE (payment rows stay 2), BRW-006 STALE_SOURCE.
- T7.3: Exceptions list and detail with Lender ledger vs Payment source panels (ticks, highlights, rupees and paise), assign and resolve forms. Checked at 1280 and 390. 144 isolated backend tests pass; testing agent iteration_6.json.

## Deferred technical improvements (by the user's decision, not scheduled)
- Keyboard handler on clickable table rows (first cell is already a real link or button).
- Ruff style and modernisation findings (102; no behaviour, security or build errors).
- Mark stale QUEUED/RUNNING import jobs FAILED on start-up and write progress counts during processing (B-022).
- Security findings SEC-001 to SEC-006 remain open; the "approved" that opened Step 7 was read as approval of Checkpoint 2, and the fixes still need an explicit go-ahead.
- Exceptions whose condition later disappears stay open until a person resolves them (B-027); the Assign button allows a no-op reassign to the same person (B-028).

## Blocked Tasks
None. Auth: custom JWT per the Build Book (D-004), built and tested in Step 4.

## Remaining Tasks
T11.1-T11.2, T12.1-T12.2.

## Post-import re-verification (Checkpoint 2 items, run after the GitHub import)
- Environment: the import had no backend/.env or frontend/.env and an empty database. With the user's approval both files were recreated (platform defaults for MONGO_URL, DB_NAME, CORS_ORIGINS, REACT_APP_BACKEND_URL; FRESHNESS_HOURS=24, DEMO_MODE=true, COOKIE_SECURE=true; new random JWT_SECRET and SEED_PASSWORD_*). New demo passwords are only in memory/test_credentials.md. The synthetic seed was loaded into the empty database (counts identical to brain.md) and primed with scripts/prime_demo.sh.
- CP2-1 borrower overall status: VERIFIED. Live before any run: all 6 Org A borrowers UNVERIFIED, BRW-005 never_run 2 reason PAYMENTS_NOT_VERIFIED; one of two BRW-005 payments run: DUPLICATE with never_run 1; primed: 001-003 VERIFIED, 004 PENDING_CONFIRMATION, 005 DUPLICATE, 006 STALE_DATA. tests/test_verification_overall.py 15 passed.
- CP2-2 Verification page states: VERIFIED in a real browser (manager): success shows Overall Verified 1 of 1; injected 500 shows "Payments could not be loaded." + Try again with no table or chip; Try again after recovery loads the payments; dashboard shows its loading text. No console errors except the injected 500.
- CP2-3 safe backend tests: VERIFIED. Isolated suite: 170 passed, 138 skipped (all *_live files), 7 warnings, 105.77 s. Live database fingerprint of 20 collections identical before and after; no fc_test_* database left behind.
- CP2-4 background import: VERIFIED for graceful restart (second server on port 8002, throwaway database fc_durability, dropped afterwards): job QUEUED -> DONE, still DONE after restart, same key replayed (replayed true, same job id), payment rows 8 -> 10 and unchanged by the replay. Hard-kill mid-import not repeated; the earlier measured limitation B-022 still applies.
- Auth and roles (live): all 4 demo users log in; wrong password 401 INVALID_CREDENTIALS; no cookie 401; agent sees BRW-001..003 only and gets 404 on BRW-005; Org B sees only BRW-B01 and gets 404 on an Org A borrower; agent and manager seed reset 403; agent reconciliation run 403; admin cases 403; /auth/me has no password fields.

- T10.1: Build Book 15.2 tests A-J all pass in the isolated database (11 incl. the new second-agent test); full isolated suite 171 passed, 138 skipped (live files); live DB fingerprint unchanged. Test G strengthened (B-041).
- T10.2: 401 on every non-public route, role matrix (3 roles x 38 routes), 40 malformed inputs never 500, cookie httpOnly, no token in browser storage, secrets in 0 tracked files / logs / bundle, agent 404 on another agent's borrower, Org A 404 on every Org B record and no list leak.
- T10.3: testing agent iteration_14 (one failure: filter focus ring) and iteration_15 (fixed, 100%); 4 breakpoints, forms, empty states, keyboard path, console clean. Open design question B-042 (768 px tables scroll inside the card).

## Next Action
STEP 10 COMPLETE. Waiting for the user's approval before Step 11 (deployment). Earlier: Checkpoint 2 items re-verified after import. Steps 7-9 done and verified (iteration_6 to iteration_11). CHECKPOINT 3 reached; Step 10 was started (iteration_12, iteration_13) but never closed. Waiting for the user's decision on Checkpoint 3 and Step 10; no new step is started.
