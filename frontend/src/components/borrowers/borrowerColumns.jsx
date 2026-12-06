import { StatusChip } from "@/components/common/StatusChip";
import { formatDate, formatPaise } from "@/utils/format";

export const DpdChip = ({ bucket, dpd }) => (
  <span className="inline-flex h-6 items-center whitespace-nowrap rounded-pill bg-surface-soft px-3 text-label font-medium text-ink">
    {bucket === "Current" ? "Current" : `${bucket} days`}{dpd > 0 && <span className="ml-1 hidden lg:inline">· {dpd}d</span>}
  </span>
);

export const borrowerColumns = [
  { key: "borrower", label: "Borrower", render: (r) => <span>{r.full_name}<span className="block text-label font-normal text-mute">{r.borrower_ref} · {r.loan_refs.join(", ")}</span></span> },
  { key: "outstanding", label: "Outstanding", align: "right", render: (r) => <span className="whitespace-nowrap font-medium">{formatPaise(r.outstanding_paise)}</span> },
  { key: "last", label: "Last payment", render: (r) => (r.last_payment ? <span className="whitespace-nowrap">{formatPaise(r.last_payment.amount_paise)}<span className="block text-label text-mute">{formatDate(r.last_payment.txn_at)}</span></span> : <span className="text-mute">None yet</span>) },
  { key: "verification", label: "Verification", render: (r) => <StatusChip status={r.verification_status} /> },
  { key: "dpd", label: "DPD", render: (r) => <DpdChip bucket={r.dpd_bucket} dpd={r.dpd} /> },
  { key: "agent", label: "Agent", render: (r) => r.agent?.full_name || <span className="text-mute">Unassigned</span> },
];
