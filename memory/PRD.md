# FieldCollect PRD (summary; full detail in /app/brain.md and /app/TASKS.md)
Verification-first debt recovery MVP for Indian lenders. No recovery action is recommended unless the account position is verified against payment and lender records. React + FastAPI + MongoDB, custom JWT cookie auth, integer paise, synthetic data only, design.md followed strictly.

## Done
- Steps 1-5 (2026-12): foundation, design shell, DB/seed/audit, custom JWT auth with roles, borrower list + borrower 360 (tests: 106 backend pass, iteration_3.json).

- Step 6 (2026-12): sample-file import (idempotent, background), 10-check verification engine, Verification screen (168 backend tests pass, iteration_4.json). Checkpoint 2 finalised: overall status rule, Verification page error state, isolated tests (120 passed), durability test; awaiting user approval.

## Open
- Step 7+ (reconciliation, recommendations, cases, audit, admin) awaits user approval and prompt.
- Security findings SEC-001..SEC-004 unresolved (not approved for fixing).
- Borrower list filtering is in-memory (5000 cap); move to Mongo queries before real volumes.
