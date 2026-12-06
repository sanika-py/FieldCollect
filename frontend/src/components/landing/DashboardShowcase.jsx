import { Chip } from "./shared";

const TILES = [
  { label: "Payment verification", value: "Verified", tone: "lime" },
  { label: "Reconciliation", value: "Awaiting ledger", tone: "amber" },
  { label: "Open exceptions", value: "1 open", tone: "purple" },
  { label: "Recommendation", value: "HOLD", tone: "amber" },
];

const PAYMENTS = [
  { date: "05 Dec", ref: "•••• 4821", amt: "₹4,500.00", ver: ["Verified", "lime"], led: ["Awaiting", "amber"] },
  { date: "05 Nov", ref: "•••• 3307", amt: "₹4,500.00", ver: ["Verified", "lime"], led: ["Matched", "lime"] },
  { date: "05 Oct", ref: "•••• 1962", amt: "₹4,200.00", ver: ["Needs review", "purple"], led: ["Discrepancy", "purple"] },
];

const Tile = ({ label, value, tone }) => (
  <div className="rounded-control border border-border bg-white p-3">
    <p className="text-[11px] text-mute">{label}</p>
    <div className="mt-2"><Chip tone={tone}>{value}</Chip></div>
  </div>
);

const Payments = () => (
  <div className="rounded-control border border-border bg-white">
    <div className="grid grid-cols-[1fr_1fr_1fr] gap-2 border-b border-border px-3 py-2 text-[11px] font-medium text-mute sm:grid-cols-[0.7fr_1fr_1fr_1fr_1fr]">
      <span className="hidden sm:block">Date</span><span className="hidden sm:block">Reference</span><span>Amount</span><span>Verification</span><span>Ledger</span>
    </div>
    {PAYMENTS.map((p) => (
      <div key={p.ref} className="grid grid-cols-[1fr_1fr_1fr] items-center gap-2 border-b border-border px-3 py-2.5 text-[12px] text-ink last:border-0 sm:grid-cols-[0.7fr_1fr_1fr_1fr_1fr]">
        <span className="hidden whitespace-nowrap sm:block">{p.date}</span><span className="hidden text-mute sm:block">{p.ref}</span><span className="font-medium">{p.amt}</span>
        <span><Chip tone={p.ver[1]}>{p.ver[0]}</Chip></span><span><Chip tone={p.led[1]}>{p.led[0]}</Chip></span>
      </div>
    ))}
  </div>
);

const Screen = () => (
  <div className="min-w-0 overflow-hidden rounded-[12px] bg-surface text-left">
    <div className="flex items-center justify-between border-b border-border bg-white px-4 py-2.5">
      <div className="flex items-center gap-2">
        <span className="h-2.5 w-2.5 rounded-full bg-lime" aria-hidden="true" />
        <span className="text-[12px] font-medium text-ink">FieldCollect</span>
        <span className="hidden text-[11px] text-mute sm:inline">/ Borrowers / BRW-001</span>
      </div>
      <span className="rounded-pill bg-ink px-2.5 py-0.5 text-[10px] font-medium text-white">Synthetic demo data</span>
    </div>
    <div className="space-y-3 p-3 sm:p-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="text-[11px] text-mute">Borrower account</p>
          <p className="text-body font-medium text-ink">BRW-001 · Sample borrower</p>
        </div>
        <p className="text-[11px] text-mute">Loan LN-1001 · EMI 5 of 12</p>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{TILES.map((t) => <Tile key={t.label} {...t} />)}</div>
      <Payments />
      <div className="flex flex-wrap items-center gap-2 rounded-control bg-white px-3 py-2.5 text-[12px] text-ink">
        <Chip tone="amber">HOLD</Chip>
        <span>A payment is still pending ledger confirmation. Manager review required.</span>
      </div>
    </div>
  </div>
);

export const DashboardShowcase = () => (
  <div data-testid="why-dashboard-showcase" className="flex h-full flex-col justify-center rounded-panel bg-lime px-5 py-10 sm:px-10 sm:py-14">
    <div className="mx-auto w-full max-w-[640px]" aria-label="Illustrative FieldCollect dashboard with synthetic data" role="img">
      <div className="rounded-t-[20px] bg-ink p-2 shadow-float sm:p-2.5"><Screen /></div>
      <div className="mx-auto h-3 w-[104%] -translate-x-[2%] rounded-b-[14px] bg-ink" aria-hidden="true" />
    </div>
  </div>
);
