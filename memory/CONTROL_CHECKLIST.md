# Step 9 control checklist (every button, link and input; tick when verified in the browser)

Legend: [ ] not checked, [x] checked and works. Roles: M = manager, A = agent, Ad = admin.

## Shell (all screens)
- [x] Skip link (shell-skip-link) moves focus to main
- [x] Brand link (app-header-brand) goes to the role home
- [x] Nav links per role (nav-link-<key>): M dashboard, borrowers, verification, reconciliation, recommendations, cases, audit (7); Ad dashboard, borrowers, reconciliation, audit, admin; A borrowers, verification, recommendations, cases
- [x] Mobile menu button (app-header-menu-button) opens and closes (Escape closes) at 390 px
- [x] Sign out (app-header-sign-out-button) ends the session and returns to login

## Login
- [x] Email and password inputs, Sign in button (login-submit-button), error on wrong password

## Dashboard (M, Ad)
- [x] Refresh button (dashboard-refresh-button) refetches
- [x] Profile chip (dashboard-profile-chip) shows name and role
- [x] Three KPI cards only (kpi-card-verified, kpi-card-exceptions, kpi-card-holds); percentage chip only when prior value exists; sparkline only with 2+ points
- [x] Volume chart legend, axis labels, range label
- [x] Attention links (attention-link-<id>) open the borrower record
- [x] Recent verification links (recent-link-<ref>) open the borrower record
- [x] Retry button on error state (dashboard-retry-button)

## Audit (M, Ad)
- [x] Event, entity, actor, from, to filters change the list and the count
- [x] Clear filters button
- [x] Show details toggle per row, Show more button
- [x] Empty, loading and error (retry) states

## Borrowers and Borrower 360 (M, A)
- [x] Search box, status and DPD filters, Clear, pagination
- [x] Row link opens the profile; back link returns
- [x] Profile tabs or sections render without dead controls

## Verification (M, A)
- [x] Borrower select, Run verification button, result list, retry on error

## Reconciliation (M, Ad)
- [x] Run reconciliation, status and type filters, Clear filters
- [x] Exception row opens detail; Assign form; Resolve form opens a confirmation dialog (Go back / Yes, resolve)

## Recommendations (M, A)
- [x] Refresh recommendations, filter select
- [x] M: Approve / Release hold, Reject, Override open the decision form; Review button opens a confirmation dialog (Go back / Yes)
- [x] M: agent select plus Create case; Open case link
- [x] A: no approve, reject, override or create buttons

## Cases (M, A)
- [x] Row or card opens the case page
- [x] Case page: activity form (note, call, visit, promise), follow-up, assign (M), close or reopen (M), escalate
- [x] Checklist and no-messages note visible

## Keyboard and accessibility
- [x] Focus ring visible on every control (2 px ink outline, lime on ink)
- [x] Text contrast at least 4.5:1 (muted text token is #6b6b6b)
- [x] No horizontal page scroll at 390, 768, 1280 and 1440 px
