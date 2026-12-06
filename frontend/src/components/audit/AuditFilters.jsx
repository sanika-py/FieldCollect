import { PillButton } from "@/components/common/PillButton";
import { AUD } from "@/constants/testIds";

const SELECT = "h-control min-w-0 rounded-pill border bg-white px-5 text-small text-ink";
const label = (v) => v.replace(/_/g, " ").toLowerCase();

export const AuditFilters = ({ options, value, onChange, onClear, active }) => (
  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
    <label className="flex flex-col gap-1 text-label text-mute">Event type
      <select data-testid={AUD.filterEvent} value={value.event_type} onChange={(e) => onChange({ event_type: e.target.value })} className={SELECT}>
        <option value="">All events</option>{(options?.event_types || []).map((v) => <option key={v} value={v}>{label(v)}</option>)}
      </select>
    </label>
    <label className="flex flex-col gap-1 text-label text-mute">Entity
      <select data-testid={AUD.filterEntity} value={value.entity_type} onChange={(e) => onChange({ entity_type: e.target.value })} className={SELECT}>
        <option value="">All entities</option>{(options?.entity_types || []).map((v) => <option key={v} value={v}>{label(v)}</option>)}
      </select>
    </label>
    <label className="flex flex-col gap-1 text-label text-mute">Who
      <select data-testid={AUD.filterActor} value={value.actor_id} onChange={(e) => onChange({ actor_id: e.target.value })} className={SELECT}>
        <option value="">Everyone</option>{(options?.actors || []).map((u) => <option key={u.id} value={u.id}>{u.full_name}</option>)}
      </select>
    </label>
    <label className="flex flex-col gap-1 text-label text-mute">From
      <input data-testid={AUD.filterFrom} type="date" value={value.from} onChange={(e) => onChange({ from: e.target.value })} className={SELECT} />
    </label>
    <label className="flex flex-col gap-1 text-label text-mute">To
      <input data-testid={AUD.filterTo} type="date" value={value.to} min={value.from || undefined} onChange={(e) => onChange({ to: e.target.value })} className={SELECT} />
    </label>
    {active && <div className="sm:col-span-2 lg:col-span-5"><PillButton data-testid={AUD.clear} variant="secondary" onClick={onClear}>Clear filters</PillButton></div>}
  </div>
);
