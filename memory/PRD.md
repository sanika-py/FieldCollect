# FieldCollect PRD (summary; full detail in /app/brain.md and /app/TASKS.md)
Verification-first debt recovery MVP for Indian lenders. No recovery action is recommended unless the account position is verified against payment and lender records. React + FastAPI + MongoDB, custom JWT cookie auth, integer paise, synthetic data only, design.md followed strictly.

## Done
- Steps 1-5 (2026-12): foundation, design shell, DB/seed/audit, custom JWT auth with roles, borrower list + borrower 360 (tests: 106 backend pass, iteration_3.json).

## Open
- Step 6+ (verification engine, reconciliation, recommendations, cases, audit, admin) awaits user prompt; approval checkpoint after Step 6.
- Security findings SEC-001..SEC-004 unresolved (not approved for fixing).
- Borrower list filtering is in-memory (5000 cap); move to Mongo queries before real volumes.
