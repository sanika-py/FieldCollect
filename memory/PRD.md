# FieldCollect PRD (summary; full detail in /app/brain.md and /app/TASKS.md)
Verification-first debt recovery MVP for Indian lenders. No recovery action is recommended unless the account position is verified against payment and lender records. React + FastAPI + MongoDB, custom JWT cookie auth, integer paise, synthetic data only, design.md followed strictly.

## Done
- Steps 1-5 (2026-12): foundation, design shell, DB/seed/audit, custom JWT auth with roles, borrower list + borrower 360 (tests: 106 backend pass, iteration_3.json).

- Step 6 (2026-12): sample-file import (idempotent, background), 10-check verification engine, Verification screen (168 backend tests pass, iteration_4.json). Checkpoint 2 approved. Step 7 (2026-12): reconciliation engine, six exception classes, exceptions list/detail screens with assign and resolve (144 isolated backend tests pass, iteration_6.json).

## Open
- Step 8+ (recommendations, cases, audit, admin) awaits the user prompt.
- Security findings SEC-001..SEC-006 still unfixed pending explicit go-ahead.
- Security findings SEC-001..SEC-004 unresolved (not approved for fixing).
- Borrower list filtering is in-memory (5000 cap); move to Mongo queries before real volumes.
