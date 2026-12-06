import { Link } from "react-router-dom";
import { StatusChip } from "@/components/common/StatusChip";
import { reasonText } from "@/components/recovery/labels";
import { DASH } from "@/constants/testIds";
import { formatDateTime, formatPaise } from "@/utils/format";

const CARD = "space-y-4 rounded-card border bg-white p-5 shadow-card";

export const AttentionCard = ({ data }) => (
  <article data-testid={DASH.attention} className={CARD}>
    <h2 className="text-h3 text-ink">Accounts needing attention <span className="text-small text-mute">({data.count})</span></h2>
    {data.items.length === 0 ? <p data-testid={DASH.attentionEmpty} className="text-small text-mute">Nothing is blocked right now.</p> : (
      <ul className="divide-y">
        {data.items.map((a) => (
          <li key={a.borrower_id} className="flex flex-wrap items-center justify-between gap-2 py-3 first:pt-0 last:pb-0">
            <Link data-testid={DASH.attentionLink(a.borrower_id)} to={`/borrowers/${a.borrower_id}`} className="min-w-0 text-small text-ink underline">
              {a.borrower_name}<span className="block text-label text-mute no-underline">{a.borrower_ref} · {a.loan_ref} · {reasonText(a.reason_code)}</span>
            </Link>
            <span className="shrink-0"><StatusChip status={a.action} /></span>
          </li>
        ))}
      </ul>
    )}
  </article>
);

export const RecentVerifications = ({ items }) => (
  <article data-testid={DASH.recent} className={CARD}>
    <h2 className="text-h3 text-ink">Recent verifications</h2>
    {items.length === 0 ? <p data-testid={DASH.recentEmpty} className="text-small text-mute">No payment has been verified yet.</p> : (
      <ul className="divide-y">
        {items.map((v) => (
          <li key={v.txn_id} className="flex flex-wrap items-center justify-between gap-2 py-3 first:pt-0 last:pb-0">
            <span className="min-w-0 text-small text-ink">
              {v.borrower_id ? <Link data-testid={DASH.recentLink(v.txn_id)} to={`/borrowers/${v.borrower_id}`} className="underline">{v.borrower_name}</Link> : "Unknown borrower"}
              <span className="block text-label text-mute">{v.txn_ref} · {formatPaise(v.amount_paise)} · {formatDateTime(v.verified_at)}</span>
            </span>
            <span className="shrink-0"><StatusChip status={v.status} /></span>
          </li>
        ))}
      </ul>
    )}
  </article>
);

export const OperationalSummary = ({ d }) => {
  const rows = [
    ["borrowers", "Total borrowers", d.total_borrowers], ["loans", "Active loan accounts", d.active_loan_accounts], ["pending", "Payments pending confirmation", d.payments.pending_confirmation],
    ["eligible", "Eligible for follow-up", d.recovery.eligible_for_follow_up], ["cases", "Cases assigned", d.recovery.cases_assigned], ["outstanding", "Lender-confirmed outstanding", formatPaise(d.outstanding_lender_confirmed_paise)],
    ...Object.entries(d.dpd_buckets).map(([k, v]) => [`dpd-${k}`, `Days past due ${k}`, v]),
  ];
  return (
    <article data-testid={DASH.summary} className={CARD}>
      <h2 className="text-h3 text-ink">Operational summary</h2>
      <dl className="divide-y">
        {rows.map(([key, label, value]) => <div key={key} data-testid={DASH.summaryRow(key)} className="flex items-center justify-between gap-3 py-2 text-small first:pt-0 last:pb-0"><dt className="text-mute">{label}</dt><dd className="font-medium text-ink">{value}</dd></div>)}
      </dl>
      <p className="text-label text-mute">Balances are lender-confirmed. Sample data, as of {formatDateTime(d.as_of)}.</p>
    </article>
  );
};
