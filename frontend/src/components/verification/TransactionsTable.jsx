import { DataTable } from "@/components/common/DataTable";
import { StatusChip } from "@/components/common/StatusChip";
import { VERIFY } from "@/constants/testIds";
import { formatDate, formatDateTime, formatPaise } from "@/utils/format";

export const txnKey = (t) => `${t.txn_ref}-${t.source?.code}`;

const columns = [
  { key: "ref", label: "Reference", render: (t) => <span>{t.txn_ref}<span className="block text-label font-normal text-mute">{t.mode} · {formatDate(t.txn_at)}</span></span> },
  { key: "amount", label: "Amount", align: "right", render: (t) => <span className="whitespace-nowrap">{formatPaise(t.amount_paise)}</span> },
  { key: "source", label: "Source", render: (t) => <span>{t.source?.name}<span className="block text-label text-mute">Simulated · synced {formatDateTime(t.source?.last_sync_at)}</span></span> },
  { key: "state", label: "Source status", render: (t) => <StatusChip status={`SRC_${t.source_status}`} /> },
  { key: "verification", label: "Verification", render: (t) => <span data-testid={VERIFY.txnStatus(txnKey(t))}>{t.verification ? <StatusChip status={t.verification.status} /> : <span className="text-mute">Not run</span>}</span> },
];

export const TransactionsTable = ({ transactions, selectedId, onSelect }) => (
  <DataTable testId={VERIFY.txnTable} columns={columns} rows={transactions} rowKey={(t) => t.id} onRowClick={(t) => onSelect(t.id)} isSelected={(t) => t.id === selectedId}
    rowTestId={(t) => VERIFY.txn(txnKey(t))} cardTestId={(t) => VERIFY.txnCard(txnKey(t))} />
);
