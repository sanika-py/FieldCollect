import { useState } from "react";
import { Loader2, Scale } from "lucide-react";
import { PillButton } from "@/components/common/PillButton";
import { ExceptionsTable } from "@/components/reconciliation/ExceptionsTable";
import { EXC } from "@/constants/testIds";
import { useExceptionList, useRunReconciliation } from "@/hooks/useExceptions";

const STATUSES = [["", "All statuses"], ["OPEN", "Open"], ["ASSIGNED", "Assigned"], ["RESOLVED", "Resolved"]];
const TYPES = [["", "All types"], ["PAYMENT_NOT_IN_LEDGER", "Not in ledger"], ["AMOUNT_DIFFERENCE", "Amount difference"], ["DUPLICATE_REFERENCE", "Duplicate reference"],
  ["STALE_SOURCE", "Stale source"], ["SOURCE_UNAVAILABLE", "Source unavailable"], ["ALLOCATION_UNKNOWN", "Allocation unknown"]];
const SELECT = "h-control rounded-pill border bg-white px-5 text-small text-ink";

export default function Reconciliation() {
  const [status, setStatus] = useState("");
  const [type, setType] = useState("");
  const params = { ...(status && { status }), ...(type && { type }), limit: 100 };
  const { data, isLoading, isError, refetch } = useExceptionList(params);
  const run = useRunReconciliation();
  const filtered = status || type;

  return (
    <section data-testid={EXC.page} className="space-y-8">
      <div className="max-w-2xl space-y-3">
        <h1 className="text-h2 text-ink">Reconciliation exceptions</h1>
        <p className="text-body text-mute">Each exception is a place where the payment source and the lender ledger disagree. Open one to compare the two sides, then assign it or resolve it with a note and evidence. Source: simulated data.</p>
      </div>
      <div className="flex flex-wrap items-end gap-4">
        <PillButton data-testid={EXC.run} onClick={() => run.mutate()} disabled={run.isPending}>
          {run.isPending ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <Scale size={16} aria-hidden="true" />}
          {run.isPending ? "Reconciling…" : "Run reconciliation"}
        </PillButton>
        <label className="flex flex-col gap-1 text-label text-mute">Status
          <select data-testid={EXC.filterStatus} value={status} onChange={(e) => setStatus(e.target.value)} className={SELECT}>{STATUSES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        </label>
        <label className="flex flex-col gap-1 text-label text-mute">Type
          <select data-testid={EXC.filterType} value={type} onChange={(e) => setType(e.target.value)} className={SELECT}>{TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        </label>
        {filtered && <PillButton data-testid={EXC.clear} variant="secondary" onClick={() => { setStatus(""); setType(""); }}>Clear filters</PillButton>}
      </div>
      <div aria-live="polite" className="space-y-1">
        {run.isError && <p data-testid={EXC.runError} role="alert" className="text-small text-ink">Reconciliation could not be run. Try again.</p>}
        {run.data && <p data-testid={EXC.runSummary} className="text-small text-ink">Reconciled {run.data.count} payments: {run.data.exceptions_opened_count} new exceptions, {run.data.exceptions_existing} already open, {run.data.exceptions_already_resolved} already resolved.</p>}
        {data && <p data-testid={EXC.summary} className="text-label text-mute">{data.summary.OPEN} open · {data.summary.ASSIGNED} assigned · {data.summary.RESOLVED} resolved</p>}
      </div>
      {isLoading && <p data-testid={EXC.loading} role="status" className="flex items-center gap-3 text-body text-mute"><Loader2 size={18} className="animate-spin" aria-hidden="true" /> Loading exceptions…</p>}
      {isError && (
        <div data-testid={EXC.error} role="alert" className="space-y-4">
          <p className="text-body text-ink">Exceptions could not be loaded.</p>
          <PillButton data-testid={EXC.retry} onClick={() => refetch()}>Try again</PillButton>
        </div>
      )}
      {data && data.items.length === 0 && (
        <p data-testid={EXC.empty} className="rounded-card border bg-white p-5 text-small text-mute">
          {filtered ? "No exceptions match these filters." : "No exceptions yet. Press Run reconciliation to compare the payment sources with the lender ledger."}
        </p>
      )}
      {data && data.items.length > 0 && (
        <div className="rounded-panel bg-surface p-4 sm:p-6">
          <p data-testid={EXC.count} className="mb-4 text-label text-mute">{data.total} {data.total === 1 ? "exception" : "exceptions"}</p>
          <div className="rounded-card border bg-white p-4"><ExceptionsTable items={data.items} /></div>
        </div>
      )}
    </section>
  );
}
