import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Loader2, ShieldCheck } from "lucide-react";
import { Panel } from "@/components/borrowers/Panel";
import { PillButton } from "@/components/common/PillButton";
import { StatusChip, STATUS_MAP } from "@/components/common/StatusChip";
import { ResultPanel } from "@/components/verification/ResultPanel";
import { TransactionsTable } from "@/components/verification/TransactionsTable";
import { VERIFY } from "@/constants/testIds";
import { useBorrowerList } from "@/hooks/useBorrowers";
import { useBorrowerVerification, useRunVerification } from "@/hooks/useVerification";

const summarise = (counts) => Object.entries(counts).map(([status, n]) => `${n} ${STATUS_MAP[status]?.label || status}`).join(", ");

export default function Verification() {
  const [params, setParams] = useSearchParams();
  const borrowers = useBorrowerList({ limit: 100 });
  const borrowerId = params.get("borrower") || borrowers.data?.items?.[0]?.id || "";
  const { data, isLoading, isError, refetch } = useBorrowerVerification(borrowerId);
  const run = useRunVerification(borrowerId);
  const [selected, setSelected] = useState(null);
  const [lastRun, setLastRun] = useState(null);

  useEffect(() => { setSelected(null); setLastRun(null); run.reset(); }, [borrowerId]); // eslint-disable-line react-hooks/exhaustive-deps
  const txns = data?.transactions || [];
  const current = txns.find((t) => t.id === selected) || txns.find((t) => t.verification) || txns[0];
  const onRun = () => { setLastRun(null); run.mutate(undefined, { onSuccess: (out) => { setLastRun(out); setSelected(null); } }); };
  const items = borrowers.data?.items || [];

  return (
    <section data-testid={VERIFY.page} className="space-y-8">
      <div className="max-w-2xl space-y-3">
        <h1 className="text-h2 text-ink">Transaction verification</h1>
        <p className="text-body text-mute">Run the ten checks on each payment a source reports and read the result. A payment is Verified only when every check passes. Source: simulated data.</p>
      </div>
      {borrowers.isLoading && <p data-testid={VERIFY.borrowersLoading} role="status" className="flex items-center gap-3 text-body text-mute"><Loader2 size={18} className="animate-spin" aria-hidden="true" /> Loading borrowers…</p>}
      {borrowers.isError && (
        <div data-testid={VERIFY.borrowersError} role="alert" className="space-y-4">
          <p className="text-body text-ink">The borrower list could not be loaded, so payments cannot be shown. Check your connection and try again.</p>
          <PillButton data-testid={VERIFY.borrowersRetry} onClick={() => borrowers.refetch()}>Try again</PillButton>
        </div>
      )}
      {borrowers.isSuccess && items.length === 0 && <p data-testid={VERIFY.noBorrowers} className="rounded-card border bg-white p-5 text-small text-mute">No borrowers are assigned to you yet.</p>}
      {items.length > 0 && (
        <div className="flex flex-wrap items-end gap-4">
          <label className="flex flex-col gap-1 text-label text-mute">
            Borrower
            <select data-testid={VERIFY.borrowerSelect} value={borrowerId} onChange={(e) => setParams({ borrower: e.target.value })} className="h-control min-w-64 rounded-pill border bg-white px-5 text-small text-ink">
              {items.map((b) => <option key={b.id} value={b.id}>{b.borrower_ref} · {b.full_name}</option>)}
            </select>
          </label>
          <PillButton data-testid={VERIFY.run} onClick={onRun} disabled={run.isPending || txns.length === 0}>
            {run.isPending ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <ShieldCheck size={16} aria-hidden="true" />}
            {run.isPending ? "Running…" : "Run verification"}
          </PillButton>
          {data && (
            <div className="flex flex-wrap items-center gap-2 text-label text-mute">
              Overall <span data-testid={VERIFY.overall}><StatusChip status={data.overall_status} /></span>
              <span data-testid={VERIFY.coverage}>{data.overall.with_result} of {data.overall.total} payments checked</span>
            </div>
          )}
        </div>
      )}
      <div aria-live="polite">
        {run.isError && <p data-testid={VERIFY.runError} role="alert" className="text-small text-ink">Verification could not be run. Try again.</p>}
        {lastRun && <p data-testid={VERIFY.runSummary} className="text-small text-ink">Ran {lastRun.count} {lastRun.count === 1 ? "check set" : "check sets"}: {summarise(lastRun.counts_by_status) || "no payments to verify"}.</p>}
      </div>
      {isLoading && <p data-testid={VERIFY.loading} role="status" className="flex items-center gap-3 text-body text-mute"><Loader2 size={18} className="animate-spin" aria-hidden="true" /> Loading payments…</p>}
      {isError && (
        <div data-testid={VERIFY.error} role="alert" className="space-y-4">
          <p className="text-body text-ink">{data ? "Payments could not be refreshed; the results below may be out of date." : "Payments could not be loaded."}</p>
          <PillButton data-testid={VERIFY.retry} onClick={() => refetch()}>Try again</PillButton>
        </div>
      )}
      {data && (
        <>
          <Panel id="verify-transactions" title="Payments" note="Select a payment to read its checks">
            {txns.length ? <div className="rounded-card border bg-white p-4"><TransactionsTable transactions={txns} selectedId={current?.id} onSelect={setSelected} /></div>
              : <p data-testid={VERIFY.noTxns} className="rounded-card border bg-white p-5 text-small text-mute">The payment sources have reported no payments for this borrower.</p>}
          </Panel>
          {txns.length > 0 && <ResultPanel txn={current} />}
        </>
      )}
    </section>
  );
}
