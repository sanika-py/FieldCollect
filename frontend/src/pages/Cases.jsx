import { DataTable } from "@/components/common/DataTable";
import { PillButton } from "@/components/common/PillButton";
import { StatusChip } from "@/components/common/StatusChip";
import { CASE } from "@/constants/testIds";
import { useCases } from "@/hooks/useRecovery";
import { formatDateTime } from "@/utils/format";

const columns = [
  { key: "borrower", label: "Borrower", render: (c) => <span>{c.borrower_name}<span className="block text-label text-mute">{c.borrower_ref} · {c.loan_ref}</span></span> },
  { key: "step", label: "Next step", render: (c) => (c.recommendation ? <StatusChip status={c.recommendation.effective_action} /> : <span className="text-mute">Not worked out</span>) },
  { key: "priority", label: "Priority", render: (c) => <span className="capitalize">{c.priority.toLowerCase()}</span> },
  { key: "status", label: "Status", render: (c) => <span className="capitalize">{c.status.toLowerCase()}</span> },
  { key: "follow", label: "Follow-up", render: (c) => <span className="whitespace-nowrap">{formatDateTime(c.next_follow_up_at)}</span> },
  { key: "agent", label: "Agent", render: (c) => c.agent_name || "—" },
];

export default function Cases() {
  const { data, isLoading, isError, refetch } = useCases();
  return (
    <section data-testid={CASE.page} className="space-y-8">
      <div className="max-w-2xl space-y-3">
        <h1 className="text-h2 text-ink">Cases</h1>
        <p className="text-body text-mute">Follow-ups, notes and promises to pay for each account. Contact is logged here after it happens; nothing is sent from this system.</p>
      </div>
      {isLoading && <p className="text-small text-mute">Loading cases…</p>}
      {isError && <div data-testid={CASE.error} role="alert" className="space-y-3"><p className="text-small text-ink">Cases could not be loaded.</p><PillButton data-testid={CASE.retry} variant="secondary" onClick={() => refetch()}>Try again</PillButton></div>}
      {data && data.items.length === 0 && <p data-testid={CASE.empty} className="text-small text-mute">No cases yet. A manager can create one from a recommendation.</p>}
      {data && data.items.length > 0 && <DataTable testId={CASE.table} columns={columns} rows={data.items} rowKey={(c) => c.id} rowHref={(c) => `/cases/${c.id}`} rowTestId={(c) => CASE.row(c.id)} cardTestId={(c) => CASE.card(c.id)} />}
    </section>
  );
}
