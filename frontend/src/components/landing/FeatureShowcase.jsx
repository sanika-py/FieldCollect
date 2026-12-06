import { ArrowLeftRight, BadgeCheck, Check, Landmark, Smartphone } from "lucide-react";
import { Chip, Eyebrow } from "./shared";

const SampleTag = () => (
  <span className="absolute left-5 top-5 z-20 rounded-pill border border-border bg-white px-2.5 py-0.5 text-label text-mute">Sample data</span>
);

const Peek = ({ className, label, tone }) => (
  <div aria-hidden="true" className={`absolute left-1/2 w-[300px] rounded-card border border-border bg-white px-5 pb-10 pt-3 shadow-card ${className}`}>
    <div className="flex items-center justify-between"><span className="h-2 w-20 rounded-pill bg-surface-soft" /><Chip tone={tone}>{label}</Chip></div>
  </div>
);

const Line = ({ k, v }) => (
  <div className="flex items-center justify-between py-2 text-small">
    <span className="text-mute">{k}</span><span className="font-medium text-ink">{v}</span>
  </div>
);

const VerifyVisual = () => (
  <div className="relative flex min-h-[400px] items-end justify-center pb-8" data-testid="showcase-verify-visual">
    <SampleTag />
    <Peek className="top-[6px] -translate-x-1/2 scale-[0.84]" label="NEEDS REVIEW" tone="purple" />
    <Peek className="top-[40px] -translate-x-1/2 scale-[0.92]" label="PENDING" tone="amber" />
    <div className="fc-float relative z-10 w-[300px] rounded-[22px] border border-border bg-white p-6 shadow-float sm:w-[330px]">
      <span className="absolute -right-4 -top-4 flex h-14 w-14 items-center justify-center rounded-full bg-lime shadow-card ring-8 ring-white" aria-hidden="true">
        <Check size={24} strokeWidth={2.5} className="text-ink" />
      </span>
      <p className="text-label text-mute">Transaction amount</p>
      <p className="mt-1 text-numeric font-medium text-ink">₹4,500.00</p>
      <div className="mt-3 divide-y divide-border border-t border-border">
        <Line k="Reference" v="UTR •••• •••• 4821" />
        <Line k="Source" v="UPI · sample file" />
        <Line k="Received" v="05 Dec, 09:42 IST" />
      </div>
      <div className="mt-4 flex items-center justify-between rounded-control bg-lime-soft px-3 py-2.5">
        <span className="flex items-center gap-2 text-small font-medium text-ink"><BadgeCheck size={16} aria-hidden="true" /> Checks passed</span>
        <Chip tone="ink">VERIFIED</Chip>
      </div>
    </div>
  </div>
);

const Record = ({ icon: Icon, title, amount, dark }) => (
  <div className={`relative z-[1] w-[116px] rounded-card p-3.5 shadow-card sm:w-[180px] sm:p-4 ${dark ? "bg-ink text-white" : "border border-border bg-white text-ink"}`}>
    <span className={`flex h-9 w-9 items-center justify-center rounded-full ${dark ? "fc-bg-white-10" : "bg-surface-soft"}`}><Icon size={16} aria-hidden="true" /></span>
    <p className={`mt-4 text-label ${dark ? "fc-t-white-70" : "text-mute"}`}>{title}</p>
    <p className="mt-1 text-body font-medium">{amount}</p>
    <p className={`mt-1 text-label ${dark ? "fc-t-white-60" : "text-mute"}`}>Ref •••• 4821</p>
  </div>
);

const ReconcileVisual = () => (
  <div className="relative flex min-h-[400px] flex-col items-center justify-center gap-6 pt-12 pb-4" data-testid="showcase-reconcile-visual">
    <SampleTag />
    <div className="relative flex items-center gap-12 sm:gap-14">
      <span aria-hidden="true" className="absolute left-1/2 top-1/2 h-px w-12 -translate-x-1/2 border-t-2 border-dashed border-ink sm:w-14" />
      <Record icon={Smartphone} title="Payment source" amount="₹4,500.00" />
      <span aria-hidden="true" className="absolute left-1/2 top-1/2 z-10 flex h-11 w-11 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-lime ring-4 ring-surface">
        <ArrowLeftRight size={18} className="text-ink" />
      </span>
      <Record icon={Landmark} title="Lender ledger" amount="₹4,500.00" dark />
    </div>
    <div className="flex flex-wrap justify-center gap-2">
      <Chip tone="lime">MATCHED</Chip><Chip tone="purple">DISCREPANCY</Chip><Chip tone="amber">AWAITING CONFIRMATION</Chip>
    </div>
    <div className="fc-float w-52 rounded-card border border-border bg-white p-3.5 shadow-float [animation-delay:1.2s]" data-testid="showcase-reconcile-status">
      <p className="text-label text-mute">Reconciliation</p>
      <p className="mt-1 flex items-center gap-2 text-small font-medium text-ink"><span className="h-2 w-2 rounded-full bg-lime" aria-hidden="true" /> Ledger agrees</p>
    </div>
  </div>
);

const Panel = ({ testId, visual, title, text }) => (
  <article data-testid={testId} className="overflow-hidden rounded-panel border border-border bg-surface px-6 pb-10 pt-4 sm:px-10">
    {visual}
    <div className="mx-auto max-w-md text-center">
      <h3 className="text-h3 font-medium text-ink">{title}</h3>
      <p className="mt-3 text-body leading-relaxed text-mute">{text}</p>
    </div>
  </article>
);

export const FeatureShowcase = () => (
  <section id="features" data-testid="landing-features-section" className="mx-auto w-full max-w-container px-gutter py-section">
    <div className="mx-auto max-w-2xl text-center">
      <div className="flex justify-center"><Eyebrow>Core features</Eyebrow></div>
      <h2 data-testid="landing-features-title" className="mt-5 text-h2 font-medium tracking-tight text-ink">Powerful Verification. Clearer Decisions.</h2>
      <p className="mt-5 text-body leading-relaxed text-mute md:text-[17px]">Bring payment information and lender records together to understand the true status of every borrower account.</p>
    </div>
    <div className="mt-14 grid gap-6 lg:grid-cols-2">
      <Panel testId="showcase-panel-verification" visual={<VerifyVisual />} title="Know Which Payments Are Verified" text="Validate payment records against available transaction evidence before making recovery decisions." />
      <Panel testId="showcase-panel-reconciliation" visual={<ReconcileVisual />} title="Find What Doesn't Match" text="Compare payment information with lender records and identify missing entries, amount differences, and unresolved discrepancies." />
    </div>
  </section>
);
