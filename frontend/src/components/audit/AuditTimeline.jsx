import { useState } from "react";
import { AUD } from "@/constants/testIds";
import { formatDateTime } from "@/utils/format";

const STATUS = [["BLOCKED", "Blocked"], ["REJECTED", "Rejected"], ["OVERRIDDEN", "Overridden"], ["APPROVED", "Approved"], ["RESOLVED", "Resolved"], ["FAIL", "Failed"], ["OPENED", "Opened"], ["CREATED", "Created"], ["ASSIGNED", "Assigned"], ["ESCALATED", "Escalated"], ["LOGIN_SUCCESS", "Signed in"], ["LOGOUT", "Signed out"]];
export const statusLabel = (event) => (STATUS.find(([k]) => event.includes(k)) || [null, "Recorded"])[1];
const text = (v) => v.replace(/_/g, " ").toLowerCase();

const Row = ({ r }) => {
  const [open, setOpen] = useState(false);
  const detail = r.before || r.after;
  return (
    <li data-testid={AUD.row(r.id)} className="space-y-2 border-l-2 border-ink py-3 pl-4">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <time dateTime={r.at} className="text-label text-mute">{formatDateTime(r.at)}</time>
        <span data-testid={AUD.status(r.id)} className="rounded-pill bg-surface-soft px-3 py-1 text-label text-ink">{statusLabel(r.event_type)}</span>
        <span className="text-small font-medium text-ink">{text(r.event_type)}</span>
      </div>
      <p className="text-small text-ink">{text(r.entity_type)} <span className="text-mute">{r.entity_id.slice(0, 8)}</span> by {r.actor_name || "unknown"} <span className="text-mute">({(r.actor_role || "").toLowerCase()}, stage {r.stage.toLowerCase()})</span></p>
      {detail && (
        <>
          <button data-testid={AUD.detailToggle(r.id)} type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="text-label text-ink underline">{open ? "Hide details" : "Show details"}</button>
          {open && <pre className="max-w-full overflow-x-auto whitespace-pre-wrap break-words rounded-card bg-surface p-3 text-label text-ink">{JSON.stringify({ before: r.before, after: r.after }, null, 2)}</pre>}
        </>
      )}
    </li>
  );
};

export const AuditTimeline = ({ items }) => <ol data-testid={AUD.list} className="space-y-1">{items.map((r) => <Row key={r.id} r={r} />)}</ol>;
