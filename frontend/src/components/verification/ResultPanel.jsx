import { ChecksTable } from "@/components/verification/ChecksTable";
import { Empty, Panel } from "@/components/borrowers/Panel";
import { StatusChip } from "@/components/common/StatusChip";
import { VERIFY } from "@/constants/testIds";
import { formatDateTime, formatPaise } from "@/utils/format";

export const ResultPanel = ({ txn }) => {
  const result = txn?.verification;
  return (
    <section data-testid={VERIFY.result} aria-labelledby="verify-result-title" className="rounded-panel bg-surface p-6 sm:p-8">
      <div className="mb-6 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h2 id="verify-result-title" className="text-h3 text-ink">{txn ? `Checks for ${txn.txn_ref}` : "Checks"}</h2>
        {txn && <p className="text-label text-mute">{formatPaise(txn.amount_paise)} · {txn.mode} · Source: simulated</p>}
      </div>
      {!txn && <Empty>Select a payment to read its checks.</Empty>}
      {txn && !result && <p data-testid={VERIFY.resultNotRun} className="rounded-card border bg-white p-5 text-small text-mute">This payment has not been verified yet. Press Run verification to apply the ten checks. Until then its status is Unverified and no recovery action can be recommended.</p>}
      {result && (
        <div className="space-y-6">
          <div className="space-y-3 rounded-card border bg-white p-5">
            <div className="flex flex-wrap items-center gap-3">
              <span data-testid={VERIFY.resultStatus}><StatusChip status={result.status} /></span>
              <span data-testid={VERIFY.resultTime} className="text-label text-mute">Checked {formatDateTime(result.verified_at)} · rules {result.rule_version}</span>
            </div>
            <p data-testid={VERIFY.resultExplanation} className="text-small text-ink">{result.explanation}</p>
            <p className="text-label text-mute">Evidence: {result.source_refs.join(" · ")}</p>
          </div>
          <div className="rounded-card border bg-white p-4"><ChecksTable checks={result.checks} /></div>
        </div>
      )}
    </section>
  );
};
