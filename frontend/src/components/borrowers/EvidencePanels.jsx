import { Link } from "react-router-dom";
import { Empty, Panel } from "@/components/borrowers/Panel";
import { StatusChip } from "@/components/common/StatusChip";
import { CHECK_LABELS } from "@/components/verification/ChecksTable";
import { formatDateTime, formatPaise } from "@/utils/format";

const coverage = (o) => (o.total === 0
  ? "No payments have been received from the sources, so there is nothing to verify and no recovery action can be recommended."
  : `${o.with_result} of ${o.total} payments have a verification result${o.never_run ? `; ${o.never_run} not yet verified, so the overall status cannot be Verified` : ""}.`);

export const VerificationPanel = ({ latest, overall, borrowerId, canRun }) => (
  <Panel id="verification" title="Verification" note="Overall status: the most serious result across this borrower's payments">
    <div className="space-y-3 rounded-card border bg-white p-5">
      <div className="flex flex-wrap items-center gap-3">
        <StatusChip status={overall.status} />
        {latest && <span className="text-label text-mute">Latest check {formatDateTime(latest.verified_at)}</span>}
      </div>
      <p data-testid="verification-coverage" className="text-small text-mute">{coverage(overall)}</p>
      {latest && <p className="text-small text-ink">{latest.explanation}</p>}
      {latest?.failed_checks.length > 0 && <p className="text-label text-mute">Checks needing attention: {latest.failed_checks.map((n) => CHECK_LABELS[n] || n).join(", ")}</p>}
      {canRun && <Link data-testid="verification-open-link" to={`/verification?borrower=${borrowerId}`} className="inline-block text-small font-medium text-ink underline">Open payment checks</Link>}
    </div>
  </Panel>
);

export const ReconciliationPanel = ({ records }) => (
  <Panel id="reconciliation" title="Reconciliation history" note="Lender ledger compared with the payment source">
    {records.length ? (
      <ul className="space-y-3">{records.map((r) => (
        <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 rounded-card border bg-white p-4 text-small">
          <span>{r.notes || "Reconciliation record"}</span><span className="text-mute">Difference {formatPaise(r.diff_paise)} · {r.status}</span>
        </li>))}</ul>
    ) : <Empty>No reconciliation has been run for this borrower yet.</Empty>}
  </Panel>
);

export const ActivityPanel = ({ activities }) => (
  <Panel id="activity" title="Activity timeline" note="Calls, visits, notes and promises to pay">
    {activities.length ? (
      <ol className="space-y-3">{activities.map((a) => (
        <li key={a.id} className="rounded-card border bg-white p-4 text-small"><span className="font-medium text-ink">{a.type.replace(/_/g, " ").toLowerCase()}</span> · {formatDateTime(a.at)}<p className="mt-1 text-mute">{a.note || a.outcome}</p></li>))}</ol>
    ) : <Empty>No contact or notes have been logged for this borrower yet.</Empty>}
  </Panel>
);

export const RecommendationPanel = ({ recommendation }) => (
  <Panel id="recommendation" title="Recommendation" note="Fixed rules only, no AI decisions">
    {recommendation ? (
      <div className="space-y-3 rounded-card border bg-white p-5">
        <div className="flex flex-wrap items-center gap-3"><StatusChip status={recommendation.action_enum} /><span className="text-label text-mute">Generated {formatDateTime(recommendation.generated_at)}</span></div>
        <p className="text-small text-ink">Reasons: {recommendation.reason_codes.join(", ")}</p>
      </div>
    ) : <Empty>No recommendation has been produced yet. One is generated after the payments are verified and reconciled.</Empty>}
  </Panel>
);
