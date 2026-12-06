import { DataTable } from "@/components/common/DataTable";
import { StatusChip } from "@/components/common/StatusChip";
import { EXC } from "@/constants/testIds";
import { formatDate, formatPaise } from "@/utils/format";

export const diffText = (p) => (p === null || p === undefined ? "—" : p === 0 ? "No difference" : `${formatPaise(Math.abs(p))} (${Math.abs(p).toLocaleString("en-IN")} paise)`);

const columns = [
  { key: "type", label: "Exception", render: (e) => <StatusChip status={e.exception_type} /> },
  { key: "borrower", label: "Borrower", render: (e) => <span>{e.borrower?.full_name}<span className="block text-label text-mute">{e.borrower?.borrower_ref} · {e.loan_ref}</span></span> },
  { key: "payment", label: "Payment", render: (e) => <span>{e.txn_ref}<span className="block text-label text-mute">{e.source_code}</span></span> },
  { key: "diff", label: "Difference", align: "right", render: (e) => <span className="whitespace-nowrap">{diffText(e.diff_paise)}</span> },
  { key: "status", label: "Status", render: (e) => <StatusChip status={`EX_${e.status}`} /> },
  { key: "assignee", label: "Assignee", render: (e) => <span className="whitespace-nowrap">{e.assigned_to?.full_name || <span className="text-mute">Nobody yet</span>}</span> },
  { key: "opened", label: "Opened", render: (e) => <span className="whitespace-nowrap">{formatDate(e.opened_at)}</span> },
];

export const ExceptionsTable = ({ items }) => (
  <DataTable testId={EXC.table} columns={columns} rows={items} rowKey={(e) => e.id} rowHref={(e) => `/reconciliation/${e.id}`} rowTestId={(e) => EXC.row(e.id)} cardTestId={(e) => EXC.card(e.id)} />
);
