import { useState } from "react";
import { Loader2, ShieldCheck } from "lucide-react";
import { PillButton } from "@/components/common/PillButton";
import { RecommendationCard } from "@/components/recovery/RecommendationCard";
import { REC } from "@/constants/testIds";
import { useRecommendations, useRunRecommendations } from "@/hooks/useRecovery";

const FILTERS = [["", "All"], ["PROCEED", "Eligible"], ["HOLD", "Hold"], ["WAIT", "Wait"], ["REVIEW", "Review"], ["INVESTIGATE", "Investigate"], ["REFRESH_DATA", "Refresh data"], ["INSUFFICIENT_EVIDENCE", "Insufficient evidence"]];

export default function Recommendations() {
  const [action, setAction] = useState("");
  const { data, isLoading, isError, refetch } = useRecommendations(action ? { action } : {});
  const run = useRunRecommendations();
  return (
    <section data-testid={REC.page} className="space-y-8">
      <div className="max-w-2xl space-y-3">
        <h1 className="text-h2 text-ink">Next steps</h1>
        <p className="text-body text-mute">The permitted next action for each account, worked out from verified payments and the lender ledger. Nothing here sends a message to a borrower.</p>
      </div>
      <div className="flex flex-wrap items-end gap-4">
        <PillButton data-testid={REC.run} onClick={() => run.mutate()} disabled={run.isPending}>
          {run.isPending ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <ShieldCheck size={16} aria-hidden="true" />}
          {run.isPending ? "Working it out…" : "Refresh recommendations"}
        </PillButton>
        <label className="flex flex-col gap-1 text-label text-mute">Show
          <select data-testid={REC.filter} value={action} onChange={(e) => setAction(e.target.value)} className="h-control rounded-pill border bg-white px-5 text-small text-ink">{FILTERS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
        </label>
      </div>
      <div aria-live="polite">
        {run.isSuccess && <p data-testid={REC.runSummary} className="text-small text-ink">{run.data.new} new, {run.data.unchanged} unchanged.</p>}
        {run.isError && <p role="alert" className="text-small text-ink">Recommendations could not be refreshed.</p>}
      </div>
      {isLoading && <p className="text-small text-mute">Loading recommendations…</p>}
      {isError && <div data-testid={REC.error} role="alert" className="space-y-3"><p className="text-small text-ink">Recommendations could not be loaded.</p><PillButton data-testid={REC.retry} variant="secondary" onClick={() => refetch()}>Try again</PillButton></div>}
      {data && data.items.length === 0 && (
        <div data-testid={REC.empty} className="space-y-3 text-small text-mute">
          <p>{action ? "No recommendation matches this filter." : "No recommendations yet. Verify and reconcile payments, then choose Refresh recommendations."}</p>
          {action && <PillButton data-testid={REC.clearFilter} variant="secondary" onClick={() => setAction("")}>Clear filter</PillButton>}
        </div>
      )}
      <div className="space-y-5">{data?.items.map((r) => <RecommendationCard key={r.id} rec={r} />)}</div>
    </section>
  );
}
