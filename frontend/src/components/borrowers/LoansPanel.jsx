import { DpdChip } from "@/components/borrowers/borrowerColumns";
import { Figure, Panel } from "@/components/borrowers/Panel";
import { PROFILE } from "@/constants/testIds";
import { formatDateTime, formatPaise } from "@/utils/format";

const Provisional = ({ testId }) => <span data-testid={testId} className="mt-2 inline-flex h-6 items-center gap-1.5 rounded-pill bg-surface-soft px-3 text-label font-medium text-ink"><span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-orange" />Provisional · not confirmed by lender</span>;

export const LoansPanel = ({ loans }) => (
  <Panel id="loans" title="Loans" note="Two separate balances: what the payment source reports and what the lender ledger confirms">
    <div className="space-y-4">
      {loans.map((loan) => (
        <div key={loan.id} data-testid={PROFILE.loan(loan.loan_ref)} className="space-y-5 rounded-card border bg-white p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-body font-medium text-ink">{loan.loan_ref} <span className="font-normal text-mute">· {loan.status === "ACTIVE" ? "Active" : "Closed"} · EMI {formatPaise(loan.emi_paise)}</span></h3>
            <DpdChip bucket={loan.dpd_bucket} dpd={loan.dpd} />
          </div>
          <div className="grid gap-6 sm:grid-cols-3">
            <Figure label="Source-reported balance" testId={PROFILE.sourceReported(loan.loan_ref)} extra={loan.provisional && <Provisional testId={PROFILE.provisional(loan.loan_ref)} />}>{formatPaise(loan.source_reported_balance_paise)}</Figure>
            <Figure label="Lender-confirmed balance" testId={PROFILE.lenderConfirmed(loan.loan_ref)} extra={<p className="mt-2 text-label text-mute">Ledger synced {formatDateTime(loan.ledger_synced_at)}</p>}>{formatPaise(loan.lender_confirmed_balance_paise)}</Figure>
            <Figure label="Overdue amount">{formatPaise(loan.overdue_paise)}</Figure>
          </div>
          {loan.provisional && <p className="text-small text-mute">The two balances differ by {formatPaise(Math.abs(loan.balance_difference_paise))}. Recovery actions should not rely on the source-reported figure until the lender ledger agrees.</p>}
        </div>
      ))}
    </div>
  </Panel>
);
