import { AlertTriangle, CheckCircle2, Clock3 } from "lucide-react";
import { Chip } from "./shared";

const KPIS = [
  { label: "Payments verified", value: "128", note: "of 142 received" },
  { label: "Awaiting ledger", value: "9", note: "gateway SUCCESS only" },
  { label: "Open exceptions", value: "5", note: "needs review" },
];

const ROWS = [
  { id: "BRW-001", pay: ["Verified", "lime"], rec: ["Pending ledger", "amber"], act: ["HOLD", "amber"] },
  { id: "BRW-003", pay: ["Verified", "lime"], rec: ["Matched", "lime"], act: ["RECOVER", "lime"] },
  { id: "BRW-005", pay: ["Duplicate ref", "purple"], rec: ["Exception", "purple"], act: ["INVESTIGATE", "purple"] },
  { id: "BRW-002", pay: ["Amount differs", "amber"], rec: ["Exception", "purple"], act: ["INVESTIGATE", "purple"] },
];

const EXCEPTIONS = ["Missing ledger entry", "Amount difference", "Stale source data"];

const Kpi = ({ label, value, note }) => (
  <div className="rounded-card border border-border bg-white p-4">
    <p className="text-label text-mute">{label}</p>
    <p className="mt-2 text-numeric font-medium text-ink">{value}</p>
    <p className="mt-1 text-label text-mute">{note}</p>
  </div>
);

const Table = () => (
  <div className="overflow-hidden rounded-card border border-border bg-white">
    <div className="grid grid-cols-4 gap-2 border-b border-border bg-surface px-4 py-2.5 text-label font-medium text-mute">
      <span>Borrower</span><span>Payment</span><span>Reconciliation</span><span>Recommendation</span>
    </div>
    {ROWS.map((r) => (
      <div key={r.id} className="grid grid-cols-4 items-center gap-2 border-b border-border px-4 py-3 last:border-0">
        <span className="text-small font-medium text-ink">{r.id}</span>
        <span><Chip tone={r.pay[1]}>{r.pay[0]}</Chip></span>
        <span><Chip tone={r.rec[1]}>{r.rec[0]}</Chip></span>
        <span><Chip tone={r.act[1]}>{r.act[0]}</Chip></span>
      </div>
    ))}
  </div>
);

const ExceptionList = () => (
  <div className="rounded-card border border-border bg-white p-4">
    <p className="text-small font-medium text-ink">Exception monitor</p>
    <ul className="mt-3 space-y-2">
      {EXCEPTIONS.map((e) => (
        <li key={e} className="flex items-center gap-2 rounded-control bg-surface px-3 py-2 text-label text-ink">
          <AlertTriangle size={14} className="text-chart-amber" aria-hidden="true" /> {e}
        </li>
      ))}
    </ul>
  </div>
);

const FloatCard = ({ className, icon: Icon, title, text, testId }) => (
  <div data-testid={testId} className={`fc-float absolute z-10 hidden w-52 rounded-card border border-border bg-white p-4 shadow-float 2xl:block ${className}`}>
    <p className="flex items-center gap-2 text-small font-medium text-ink"><Icon size={16} aria-hidden="true" /> {title}</p>
    <p className="mt-1.5 text-label leading-relaxed text-mute">{text}</p>
  </div>
);

export const LandingDashboardPreview = () => (
  <div className="relative mx-auto mt-16 max-w-[1120px] fc-rise fc-rise-3" data-testid="landing-dashboard-preview">
    <FloatCard testId="landing-float-ledger" className="-left-48 top-28" icon={Clock3} title="Gateway SUCCESS" text="Ledger confirmation still pending, so recovery is on hold." />
    <FloatCard testId="landing-float-verified" className="-right-48 bottom-24 [animation-delay:1.5s]" icon={CheckCircle2} title="Ledger agrees" text="Every payment verified and matched before RECOVER is suggested." />
    <div className="rounded-panel border border-border bg-surface p-3 shadow-float sm:p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 px-1">
        <div className="flex items-center gap-1.5" aria-hidden="true">
          <span className="h-2.5 w-2.5 rounded-full bg-border" /><span className="h-2.5 w-2.5 rounded-full bg-border" /><span className="h-2.5 w-2.5 rounded-full bg-border" />
        </div>
        <span data-testid="landing-preview-sample-label" className="rounded-pill bg-ink px-3 py-1 text-label font-medium text-white">Illustrative sample data</span>
      </div>
      <div className="grid gap-3 sm:grid-cols-3">{KPIS.map((k) => <Kpi key={k.label} {...k} />)}</div>
      <div className="mt-3 grid gap-3 lg:grid-cols-[1fr_280px]">
        <div className="overflow-x-auto"><div className="min-w-[560px]"><Table /></div></div>
        <ExceptionList />
      </div>
    </div>
  </div>
);
