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

## 2026-12-06 — Public landing page (TESTED, iteration_16.json)
- Route `/welcome` (public, outside AppShell). `/` stays the existing app entry (redirects to /login or role home).
- New files: `frontend/src/pages/LandingPage.jsx`, `frontend/src/components/landing/*` (Header, Hero, DashboardPreview, Problem, Workflow, Feature, Decision, Audience, Trust, CTA, Footer, shared), `frontend/src/styles/landing.css` (scoped `.fc-landing`).
- Only existing file changed: `frontend/src/App.js` (import + one route).
- Sign In / Access FieldCollect -> /login; Get Started -> /. Preview figures labelled illustrative sample data; no fabricated claims.
- Backlog: point marketing traffic/root domain at /welcome if desired; Privacy/Terms pages do not exist yet so footer omits them.

## 2026-12-06 — Landing as home, legal pages, demo requests (TESTED, iteration_17.json)
- `/` now: signed out -> landing page; signed in -> role home. `/welcome` kept. Get Started -> /login.
- `/privacy` and `/terms`: plain-language MVP drafts (marked draft, review with lawyer). Linked in footer and demo form.
- Demo request form (landing `#demo`): POST `/api/v1/demo-requests` (public, honeypot, consent required, 5/hour per IP + 50/hour global). Saved in `demo_requests`; alert emailed via Emergent managed email to DEMO_REQUEST_NOTIFY_EMAIL (sanikachougule18@gmail.com), reply-to = requester. GET `/api/v1/demo-requests` ADMIN only; shown on /admin under the existing stub.
- Env: EMERGENT_EMAIL_KEY, EMAIL_FROM_NAME=FieldCollect, DEMO_REQUEST_NOTIFY_EMAIL.
- Backlog: header "Request a Demo" link; pagination for demo requests; auto-reply to requester; mark request as handled.

## 2026-12-06 — Feature showcase redesign (TESTED, iteration_18.json)
- Replaced six-card FeatureSection with `FeatureShowcase.jsx` (#features: two large visual panels — payment verification card, source vs ledger reconciliation) and `WhyTeamsSection.jsx` (#why: 2 benefit cards | key-lime laptop dashboard `DashboardShowcase.jsx` | 2 benefit cards).
- Landing-only change; FeatureSection.jsx deleted; LandingPage.jsx updated. Dribbble reference screenshots were never received — built from written spec.
- 2026-12-06: Re-tuned FeatureShowcase + WhyTeamsSection to user's uploaded Dribbble references (stacked card layers, floating flow bar, staggered 3-column benefits with lime orb icons, lime gradient stage). iteration_19.json; mobile order fix verified by screenshot. Third reference (lime CTA + large footer) not yet applied.

## 2026-12-06 — Hackathon role-selection sign-in (TESTED, iteration_20.json)
- `/login` shows Admin/Manager/Agent cards + Demonstration Access note when backend DEMO_ACCESS (requires DEMO_MODE) is true; otherwise original `PasswordSignInForm` renders.
- `POST /api/v1/auth/demo-access {role}` signs in as seeded synthetic Org A user (same fc_session JWT, audit event DEMO_ACCESS). `GET` returns {enabled}. 404 when disabled.
- Original `/api/v1/auth/login` untouched. To restore production login: set DEMO_ACCESS=false in backend env.
- Backlog/risk: DEMO_ACCESS=true deploys with the app — turn off before any real-data use. Seed reset (admin, demo data only) still available to demo Admin.
- 2026-12-06: Switch role (demo only, hidden unless demo-access enabled): header icon button (sm+) opens dropdown Admin/Manager/Agent with current role ticked; mobile menu shows a 3-pill "Switch role" row. Uses POST /auth/demo-access, clears cached queries, navigates to role home. Role chip hidden while demo access on (space); Sign out is icon-only between 1024–1279px. Self-tested via screenshots (all 3 roles, 390–1600px, sign out -> role picker).
