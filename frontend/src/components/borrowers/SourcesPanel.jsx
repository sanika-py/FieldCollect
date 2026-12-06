import { Panel } from "@/components/borrowers/Panel";
import { formatDateTime } from "@/utils/format";

const hoursBetween = (later, earlier) => (new Date(later) - new Date(earlier)) / 3600000;

export const SourcesPanel = ({ sync }) => (
  <Panel id="sources" title="Data sources and sync" note={`Position as of ${formatDateTime(sync.as_of)} · Source: simulated`}>
    <ul className="space-y-3">
      {sync.ledger.map((l) => (
        <li key={l.loan_ref} className="flex flex-wrap justify-between gap-2 rounded-card border bg-white p-4 text-small"><span className="text-ink">Lender ledger · {l.loan_ref}</span><span className="text-mute">Last synced {formatDateTime(l.ledger_synced_at)}</span></li>
      ))}
      {sync.sources.map((s) => {
        const stale = hoursBetween(sync.as_of, s.last_sync_at) > sync.freshness_hours;
        return (
          <li key={s.id} data-testid={`source-${s.code}`} className="flex flex-wrap items-center justify-between gap-2 rounded-card border bg-white p-4 text-small">
            <span className="text-ink">{s.name}{s.is_simulated ? " · simulated" : ""}</span>
            <span className="flex items-center gap-2 text-mute">Last synced {formatDateTime(s.last_sync_at)}{stale && <span data-testid={`source-${s.code}-stale`} className="inline-flex h-6 items-center gap-1.5 rounded-pill bg-surface-soft px-3 text-label font-medium text-ink"><span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-orange" />Stale (over {sync.freshness_hours} h)</span>}</span>
          </li>
        );
      })}
    </ul>
  </Panel>
);
