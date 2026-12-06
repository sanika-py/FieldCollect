# FieldCollect — Verification-First Debt Recovery Platform (MVP)

A staff tool for Indian banks, NBFCs and digital lenders. It checks every payment against the lender's own records before anyone contacts a borrower.
Each account gets a rule-based recommendation (Proceed, Hold, Wait, Review, Investigate, Refresh Data, Insufficient Evidence), with the reasons, the evidence and how fresh the data is.

## Who it's for
- **Recovery Agents**: work their assigned borrowers, run checks, log calls, visits and promises to pay, and ask for escalation.
- **Recovery Managers**: watch the dashboard, review exceptions, and approve or override recommendations (with a written reason).
- **Operations / Admin**: manage users and roles, assign and resolve exceptions, upload data files, search the audit trail and export it. This role also covers Compliance and Risk.

## Core features and experience
1. **Sign-in and roles**: email + password or Google. Every screen and every record is limited to what the role allows. Agents see only the borrowers assigned to them.
2. **Dashboard**: 3 headline numbers (accounts in recovery, verified share, open exceptions), a payment-volume chart, "Accounts needing attention", "Recent verifications" and a short operations summary.
3. **Borrowers**: search plus filter pills (verification status, DPD bucket, agent). The table shows outstanding amount, last payment, status chip, DPD bucket and agent.
4. **Borrower 360°**: one page with the profile (phone, PAN and Aadhaar masked), loans, EMI schedule, payments, verification results, reconciliation, activity timeline and the current recommendation. It also shows the data source ("simulated") and when the data was last synced.
5. **Transaction verification**: a "Run verification" button runs 10 checks per payment: UTR format, source registered and active, source status, duplicate, loan and borrower match, freshness, evidence, amount, timestamp and source availability. Each payment gets one status: Verified, Pending Confirmation, Mismatch, Duplicate, Failed, Stale Data, Manual Review or Unverified. When several checks fail, the most serious status wins.
6. **Reconciliation and exceptions**: the lender ledger and the payment source sit side by side, with differences highlighted. Exceptions get a type: Payment Not in Ledger, Amount Difference, Duplicate Reference, Stale Source, Source Unavailable or Allocation Unknown. Each one can be assigned, resolved with a note, and tracked as Open, Assigned or Resolved.
7. **Recovery recommendations**: rules run top to bottom and the first match wins. Each recommendation card shows the action, reason codes, evidence, data freshness, what would change it, and whether approval is needed. A future promise to pay gives **Wait**. Proceed accounts are ranked by DPD, overdue amount and days since last contact.
8. **Manager approval**: a manager must approve releasing a Hold, the outcome of a Review or Investigate, and any Proceed on an account 90+ days overdue. Overrides need a written reason.
9. **Contact guardrails**: contact is allowed only between 08:00 and 19:00, never while the account is unreconciled, and every attempt is logged.
10. **Case management (agent workspace)**: a worklist of cases showing assignment, priority, follow-up date and status. Agents log calls, visits, notes and promises to pay (amount and date) and can escalate.
11. **Data upload (CSV)**: Admin uploads loan, EMI schedule, payment and ledger files. The app checks the columns, formats and duplicates, then shows how many rows were added, skipped as duplicates or rejected, with a downloadable report of rejected rows. Uploading the same file twice does not create duplicate records.
12. **Audit trail**: every important action is recorded and can never be edited: who did it, what changed (before and after), and when. Filters cover event, record type, user, stage and time, and results export to CSV.
13. **Administration**: a users table with role assignment, the status of each data source and its last sync, and a "reset demo data" button.
14. **Throughout**: a "Demo mode — synthetic data" banner, amounts in ₹ with Indian digit grouping (stored exactly, no rounding errors), payment modes UPI / NACH / IMPS / NEFT, and clear loading, empty and error states. No button is a dead control.

## User flow
- **Agent**: sign in → worklist → open borrower → Borrower 360° → run verification → read the recommendation → log the activity or escalate → audit entry recorded.
- **Manager**: dashboard → open exceptions → review the evidence → approve, override (with a reason) or keep on hold → audit entry recorded.
- **Admin**: upload CSV files → review the import result → assign exceptions → resolve with a note → search the audit trail → export CSV.

## UI/UX feel
- Follows the supplied design.md, adapted to a working app instead of a marketing site: near-black ink (#151515), white and soft grey surfaces, and key-lime green (#A8D936) used only for main actions, active states and status dots.
- A dark rounded navigation, pill buttons, rounded cards with soft shadows, plenty of white space and large numbers for KPIs. The font is a clean modern sans-serif.
- Status chips use consistent colours: green for verified, amber for pending or stale, red for failed, mismatch or duplicate.
- A left sidebar on desktop. On phones, screens stack into a single column so agents can use it in the field.
- No marketing page: the app opens straight to sign-in.

## Implementation phases
**Phase 1 — MVP (built now)**
Everything listed under Core features: sign-in and 3 roles, dashboard, borrowers, Borrower 360°, verification engine, reconciliation and exceptions, the 7-outcome recommendation rules, manager approvals and overrides, contact guardrails, case workspace, CSV upload, audit trail with export, administration, and labelled synthetic demo data.

**Phase 2 — Pilot and integrations**
Realistic lender data in shadow mode (run alongside the lender's current process and compare the results), live connections to lender systems and payment gateways (Razorpay, Cashfree, UPI / NACH), scheduled syncs, and email notifications for follow-ups and exceptions.

**Phase 3 — Intelligence and reach**
AI-written plain-language explanations (the AI explains but never decides), call transcription and intent detection, default-risk insights and collection forecasts, a borrower self-service portal (status, disputes, payment), richer compliance reports, and support for multiple lenders.

## Assumptions
- One lender organisation in the MVP. Every record is still tagged by organisation so more lenders can be added later.
- **sanikachougule18@gmail.com** becomes Admin on first sign-in with a verified email. Anyone else who signs up has no access until an Admin gives them the Manager or Agent role.
- All data is synthetic and clearly labelled. There are no live lender or payment connections yet. The data source is shown as "simulated".
- No AI in the MVP. Decisions and explanations come from fixed rules, as both documents specify.
- Data is treated as stale after 24 hours. Admin can change this setting.
- The 7 outcomes come from the Build Book. The MVP Plan's discrepancy types (paid but not posted, pending, failed or reversed, duplicate, loan-closure mismatch) are covered by the matching statuses and exception types.
- CSV upload uses fixed templates, which can be downloaded from the upload screen. Excel files are not supported yet.
- Rejected-row reports are generated for download. Uploaded files are not stored long-term.
- Monitoring is limited to a health check plus the audit trail. Advanced monitoring dashboards and disaster recovery come later.
