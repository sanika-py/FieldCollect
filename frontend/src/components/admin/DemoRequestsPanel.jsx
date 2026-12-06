import { useDemoRequests } from "@/hooks/useDemoRequests";
import { formatDateTime } from "@/utils/format";

const ROLE = { LENDING_OPERATIONS: "Lending operations", COLLECTIONS_MANAGER: "Collections manager", FIELD_RECOVERY: "Field recovery", OTHER: "Other" };
const EMAIL = { SENT: "Email sent", FAILED: "Email not sent", PENDING: "Sending" };

const Item = ({ r }) => (
  <li data-testid={`demo-request-row-${r.id}`} className="rounded-card border bg-white p-5">
    <div className="flex flex-wrap items-baseline justify-between gap-2">
      <p className="text-body font-medium text-ink">{r.name} · {r.organization}</p>
      <p className="text-label text-mute">{formatDateTime(r.created_at)}</p>
    </div>
    <p className="mt-1 text-small text-mute">
      <a href={`mailto:${r.email}`} className="text-ink underline underline-offset-4">{r.email}</a> · {ROLE[r.role] || r.role} · <span data-testid={`demo-request-email-status-${r.id}`}>{EMAIL[r.email_status] || r.email_status}</span>
    </p>
    {r.message && <p className="mt-3 whitespace-pre-line text-small text-ink">{r.message}</p>}
  </li>
);

export const DemoRequestsPanel = () => {
  const { data, isLoading, isError } = useDemoRequests();
  return (
    <section data-testid="admin-demo-requests" aria-labelledby="demo-requests-title" className="rounded-panel bg-surface p-6 sm:p-8">
      <div className="mb-6 flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="demo-requests-title" className="text-h3 text-ink">Demo requests</h2>
        <p className="text-label text-mute">From the public landing page, newest first</p>
      </div>
      {isLoading && <p className="text-small text-mute">Loading requests…</p>}
      {isError && <p data-testid="admin-demo-requests-error" className="text-small text-red-700">Could not load demo requests.</p>}
      {data && data.length === 0 && <p data-testid="admin-demo-requests-empty" className="rounded-card border bg-white p-5 text-small text-mute">No demo requests yet.</p>}
      {data && data.length > 0 && <ul className="space-y-3">{data.map((r) => <Item key={r.id} r={r} />)}</ul>}
    </section>
  );
};
