# FieldCollect

Verification-first debt recovery decision-support MVP for banks, NBFCs and digital lenders. **All data is synthetic.** No real lender, bank, UPI or NACH connection exists.

Central principle: no recovery action is recommended or initiated on an account position that has not been verified against the latest payment and lender records.

## Status
Step 3 of 12 done (database and backend foundation): empty UI shell, design tokens, `GET /api/health`, 17 MongoDB collections, money utilities, append-only audit logger, deterministic synthetic seed and a demo-only admin reset route (not usable until sign-in exists in Step 4). No business screens yet. See `brain.md` for decisions and `TASKS.md` for progress.

## Stack
React 19 + Tailwind 3 (CRACO), FastAPI (Python 3.11), MongoDB 7. Money is stored as integer paise.

## Layout
- `backend/server.py` entry point (imports `app.main`); `backend/app/` modular monolith.
- `frontend/src/styles/design-tokens.css` is the only place design tokens are defined (from `design.md`).
- `frontend/src/components/{layout,common}`, `pages`, `context`, `services`, `hooks`, `utils`.
- `brain.md`, `TASKS.md`, `.env.example` (names only).

## Run
Supervisor runs both services in this environment. Locally: `uvicorn server:app --port 8001` in `backend/`, `yarn start` in `frontend/`.

## Health check
`curl $REACT_APP_BACKEND_URL/api/health` returns `{"status","db","version"}`. `db` is `"connected"` or `"unavailable"`.

## Environment variables
Names only are listed in `.env.example`. Never commit values. Production values are set in Publish > Secrets.

## Retention
Synthetic demo data only; reset restores the fixed demo set. A retention policy for real data is out of scope for the MVP.
