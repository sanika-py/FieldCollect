import { Check, X } from "lucide-react";
import { DataTable } from "@/components/common/DataTable";
import { VERIFY } from "@/constants/testIds";

export const CHECK_LABELS = {
  utr_format: "Reference format",
  source_registered_active: "Source registered and enabled",
  source_status: "Source payment status",
  duplicate_check: "Duplicate check",
  loan_borrower_match: "Loan and borrower match",
  freshness: "Source freshness",
  evidence_sufficiency: "Evidence present",
  amount_sanity: "Amount sanity",
  timestamp_sanity: "Timestamp sanity",
  source_availability: "Source availability",
};

const ResultPill = ({ name, passed }) => (
  <span data-testid={VERIFY.checkResult(name)} className={`inline-flex h-6 items-center gap-1.5 rounded-pill px-3 text-label font-medium ${passed ? "bg-lime-soft text-ink" : "bg-ink text-white"}`}>
    {passed ? <Check size={14} aria-hidden="true" /> : <X size={14} aria-hidden="true" />}
    {passed ? "Pass" : "Fail"}
  </span>
);

const columns = [
  { key: "name", label: "Check", render: (c) => CHECK_LABELS[c.name] || c.name },
  { key: "result", label: "Result", render: (c) => <ResultPill name={c.name} passed={c.passed} /> },
  { key: "detail", label: "Reason", render: (c) => <span className="block text-left text-mute sm:max-w-md">{c.detail}</span> },
];

export const ChecksTable = ({ checks }) => (
  <DataTable testId={VERIFY.checksTable} columns={columns} rows={checks} rowKey={(c) => c.name} rowTestId={(c) => VERIFY.check(c.name)} cardTestId={(c) => `${VERIFY.check(c.name)}-card`} />
);
