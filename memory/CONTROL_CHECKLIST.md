# Step 9 control checklist (every button, link and input; tick when verified in the browser)

Legend: [ ] not checked, [x] checked and works. Roles: M = manager, A = agent, Ad = admin.

## Shell (all screens)
- [ ] Skip link (shell-skip-link) moves focus to main
- [ ] Brand link (app-header-brand) goes to the role home
- [ ] Nav links per role (nav-link-<key>): M dashboard, borrowers, verification, reconciliation, recommendations, cases, audit (7); Ad dashboard, borrowers, reconciliation, audit, admin; A borrowers, verification, recommendations, cases
- [ ] Mobile menu button (app-header-menu-button) opens and closes (Escape closes) at 390 px
- [ ] Sign out (app-header-sign-out-button) ends the session and returns to login

## Login
- [ ] Email and password inputs, Sign in button (login-submit-button), error on wrong password

## Dashboard (M, Ad)
- [ ] Refresh button (dashboard-refresh-button) refetches
- [ ] Profile chip (dashboard-profile-chip) shows name and role
- [ ] Three KPI cards only (kpi-card-verified, kpi-card-exceptions, kpi-card-holds); percentage chip only when prior value exists; sparkline only with 2+ points
- [ ] Volume chart legend, axis labels, range label
- [ ] Attention links (attention-link-<id>) open the borrower record
- [ ] Recent verification links (recent-link-<ref>) open the borrower record
- [ ] Retry button on error state (dashboard-retry-button)

## Audit (M, Ad)
- [ ] Event, entity, actor, from, to filters change the list and the count
- [ ] Clear filters button
- [ ] Show details toggle per row, Show more button
- [ ] Empty, loading and error (retry) states

## Borrowers and Borrower 360 (M, A)
- [ ] Search box, status and DPD filters, Clear, pagination
- [ ] Row link opens the profile; back link returns
- [ ] Profile tabs or sections render without dead controls

## Verification (M, A)
- [ ] Borrower select, Run verification button, result list, retry on error

## Reconciliation (M, Ad)
- [ ] Run reconciliation, status and type filters, Clear filters
- [ ] Exception row opens detail; Assign form; Resolve form opens a confirmation dialog (Go back / Yes, resolve)

## Recommendations (M, A)
- [ ] Refresh recommendations, filter select
- [ ] M: Approve / Release hold, Reject, Override open the decision form; Review button opens a confirmation dialog (Go back / Yes)
- [ ] M: agent select plus Create case; Open case link
- [ ] A: no approve, reject, override or create buttons

## Cases (M, A)
- [ ] Row or card opens the case page
- [ ] Case page: activity form (note, call, visit, promise), follow-up, assign (M), close or reopen (M), escalate
- [ ] Checklist and no-messages note visible

## Keyboard and accessibility
- [ ] Focus ring visible on every control (2 px ink outline, lime on ink)
- [ ] Text contrast at least 4.5:1 (muted text token is #6b6b6b)
- [ ] No horizontal page scroll at 390, 768, 1280 and 1440 px
