import { Empty, Panel } from "@/components/borrowers/Panel";
import { DataTable } from "@/components/common/DataTable";
import { StatusChip } from "@/components/common/StatusChip";
import { PROFILE } from "@/constants/testIds";
import { formatDateTime, formatPaise } from "@/utils/format";

const columns = [
  { key: "ref", label: "Reference", render: (p) => <span>{p.txn_ref}<span className="block text-label font-normal text-mute">{p.mode} · {formatDateTime(p.txn_at)}</span></span> },
  { key: "amount", label: "Source amount", align: "right", render: (p) => formatPaise(p.amount_paise) },
  { key: "state", label: "Source status", render: (p) => <StatusChip status={`SRC_${p.source_status}`} /> },
  { key: "ledger", label: "Lender ledger", render: (p) => (p.in_lender_ledger ? formatPaise(p.ledger_amount_paise) : <span className="text-mute">Not in ledger</span>) },
  { key: "source", label: "Payment source", render: (p) => p.source_name },
];

export const PaymentsPanel = ({ payments }) => (
  <Panel id="payments" title="Payments" note="Source records beside the lender ledger. Source: simulated">
    {payments.length ? <div className="rounded-card border bg-white p-4"><DataTable testId="payments-table" columns={columns} rows={payments} rowKey={(p) => p.id} rowTestId={(p) => PROFILE.payment(p.txn_ref)} cardTestId={(p) => PROFILE.payment(`${p.txn_ref}-card`)} /></div> : <Empty>No payments have been received from the payment sources for this borrower.</Empty>}
  </Panel>
);
