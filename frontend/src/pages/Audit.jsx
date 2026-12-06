import { useEffect, useState } from "react";
import { AuditFilters } from "@/components/audit/AuditFilters";
import { AuditTimeline } from "@/components/audit/AuditTimeline";
import { PillButton } from "@/components/common/PillButton";
import { AUD } from "@/constants/testIds";
import { useAudit, useAuditFilters } from "@/hooks/useDashboard";

const BLANK = { event_type: "", entity_type: "", actor_id: "", from: "", to: "" };
const PAGE = 30;

const toParams = (f, limit) => ({
  limit, ...(f.event_type && { event_type: f.event_type }), ...(f.entity_type && { entity_type: f.entity_type }), ...(f.actor_id && { actor_id: f.actor_id }),
  ...(f.from && { date_from: `${f.from}T00:00:00+05:30` }), ...(f.to && { date_to: new Date(new Date(`${f.to}T00:00:00+05:30`).getTime() + 86400000).toISOString() }),
});

export default function Audit() {
  const [filters, setFilters] = useState(BLANK);
  const [limit, setLimit] = useState(PAGE);
  const options = useAuditFilters();
  const { data, isLoading, isError, isFetching, refetch } = useAudit(toParams(filters, limit));
  useEffect(() => setLimit(PAGE), [filters]);
  const active = Object.values(filters).some(Boolean);
  const bad = filters.from && filters.to && filters.to < filters.from;
  return (
    <section data-testid={AUD.page} className="space-y-8">
      <div className="max-w-2xl space-y-3">
        <h1 className="text-h2 text-ink">Audit trail</h1>
        <p className="text-body text-mute">Every sign-in, verification, reconciliation, approval and case action is recorded here. Records cannot be edited or deleted.</p>
      </div>
      <AuditFilters options={options.data} value={filters} onChange={(p) => setFilters({ ...filters, ...p })} onClear={() => setFilters(BLANK)} active={active} />
      {bad && <p role="alert" className="text-small text-ink">The end date is before the start date.</p>}
      <div aria-live="polite">{data && <p data-testid={AUD.count} className="text-small text-mute">{data.total.toLocaleString("en-IN")} {data.total === 1 ? "event" : "events"}{active ? " match these filters" : ""}</p>}</div>
      {isLoading && <p data-testid={AUD.loading} role="status" className="text-small text-mute">Loading the audit trail…</p>}
      {isError && <div data-testid={AUD.error} role="alert" className="space-y-3"><p className="text-small text-ink">The audit trail could not be loaded.</p><PillButton data-testid={AUD.retry} variant="secondary" onClick={() => refetch()}>Try again</PillButton></div>}
      {data && data.items.length === 0 && <p data-testid={AUD.empty} className="text-small text-mute">{active ? "No events match these filters." : "Nothing has been recorded yet."}</p>}
      {data && data.items.length > 0 && <AuditTimeline items={data.items} />}
      {data && data.items.length < data.total && <PillButton data-testid={AUD.more} variant="secondary" disabled={isFetching} onClick={() => setLimit(limit + PAGE)}>{isFetching ? "Loading…" : "Show more"}</PillButton>}
    </section>
  );
}
