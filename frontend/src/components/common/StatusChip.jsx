import { cn } from "@/lib/utils";

const TONES = {
  verified: { chip: "bg-lime-soft text-ink", dot: "bg-lime" },
  proceed: { chip: "bg-lime text-ink", dot: null },
  attention: { chip: "bg-surface-soft text-ink", dot: "bg-orange" },
  blocking: { chip: "bg-ink text-white", dot: null },
  neutral: { chip: "bg-surface-soft text-ink", dot: "bg-mute" },
};

export const STATUS_MAP = {
  VERIFIED: { label: "Verified", tone: "verified" },
  PENDING_CONFIRMATION: { label: "Pending confirmation", tone: "attention" },
  STALE_DATA: { label: "Stale data", tone: "attention" },
  MANUAL_REVIEW: { label: "Manual review", tone: "attention" },
  MISMATCH: { label: "Mismatch", tone: "blocking" },
  DUPLICATE: { label: "Duplicate", tone: "blocking" },
  FAILED: { label: "Failed", tone: "blocking" },
  UNVERIFIED: { label: "Unverified", tone: "neutral" },
  PROCEED: { label: "Proceed", tone: "proceed" },
  HOLD: { label: "Hold", tone: "blocking" },
  REVIEW: { label: "Review", tone: "blocking" },
  INVESTIGATE: { label: "Investigate", tone: "blocking" },
  WAIT: { label: "Wait", tone: "attention" },
  REFRESH_DATA: { label: "Refresh data", tone: "attention" },
  INSUFFICIENT_EVIDENCE: { label: "Insufficient evidence", tone: "neutral" },
  PAID: { label: "Paid", tone: "verified" },
  PARTIAL: { label: "Partly paid", tone: "attention" },
  OVERDUE: { label: "Overdue", tone: "blocking" },
  UPCOMING: { label: "Upcoming", tone: "neutral" },
  PAYMENT_NOT_IN_LEDGER: { label: "Not in ledger", tone: "blocking" },
  AMOUNT_DIFFERENCE: { label: "Amount difference", tone: "blocking" },
  DUPLICATE_REFERENCE: { label: "Duplicate reference", tone: "blocking" },
  STALE_SOURCE: { label: "Stale source", tone: "attention" },
  SOURCE_UNAVAILABLE: { label: "Source unavailable", tone: "attention" },
  ALLOCATION_UNKNOWN: { label: "Allocation unknown", tone: "attention" },
  EX_OPEN: { label: "Open", tone: "attention" },
  EX_ASSIGNED: { label: "Assigned", tone: "neutral" },
  EX_RESOLVED: { label: "Resolved", tone: "neutral" },
  SRC_SUCCESS: { label: "Source: success", tone: "neutral" },
  SRC_PENDING: { label: "Source: pending", tone: "attention" },
  SRC_FAILED: { label: "Source: failed", tone: "blocking" },
  SRC_REVERSED: { label: "Source: reversed", tone: "blocking" },
};

export const StatusChip = ({ status, className }) => {
  const entry = STATUS_MAP[status] || { label: status, tone: "neutral" };
  const tone = TONES[entry.tone];
  return (
    <span
      data-testid={`status-chip-${String(status).toLowerCase().replace(/_/g, "-")}`}
      className={cn("inline-flex h-6 items-center gap-1.5 whitespace-nowrap rounded-pill px-3 text-label font-medium", tone.chip, className)}
    >
      {tone.dot && <span aria-hidden="true" className={cn("h-1.5 w-1.5 rounded-full", tone.dot)} />}
      {entry.label}
    </span>
  );
};
