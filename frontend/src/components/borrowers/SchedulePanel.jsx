import { Panel } from "@/components/borrowers/Panel";
import { DataTable } from "@/components/common/DataTable";
import { StatusChip } from "@/components/common/StatusChip";
import { PROFILE } from "@/constants/testIds";
import { formatDate, formatPaise } from "@/utils/format";

const columns = [
  { key: "no", label: "Instalment", render: (r) => `#${r.instalment_no} · ${formatDate(r.due_date)}` },
  { key: "due", label: "Due", align: "right", render: (r) => formatPaise(r.due_paise) },
  { key: "paid", label: "Paid", align: "right", render: (r) => formatPaise(r.paid_paise) },
  { key: "status", label: "Status", render: (r) => <StatusChip status={r.status} /> },
];

export const SchedulePanel = ({ loans }) => (
  <Panel id="schedule" title="EMI schedule" note="Lender schedule, source: simulated">
    <div className="space-y-6">
      {loans.map((loan) => (
        <div key={loan.id} className="rounded-card border bg-white p-4 sm:p-5">
          <h3 className="mb-3 text-small font-medium text-ink">{loan.loan_ref} · {loan.schedule.length} instalments</h3>
          <DataTable testId={PROFILE.schedule(loan.loan_ref)} columns={columns} rows={loan.schedule} rowKey={(r) => r.instalment_no} />
        </div>
      ))}
    </div>
  </Panel>
);
