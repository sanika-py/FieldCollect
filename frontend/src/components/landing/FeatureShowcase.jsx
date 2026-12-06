import { ArrowLeftRight, Check, Landmark, Smartphone } from "lucide-react";
import { Chip, Eyebrow } from "./shared";

const SampleTag = () => (
  <span className="absolute left-5 top-5 z-20 rounded-pill border border-border bg-white px-2.5 py-0.5 text-label text-mute">Sample data</span>
);

const Line = ({ k, v }) => (
  <div className="flex items-center justify-between py-2 text-small">
    <span className="text-mute">{k}</span><span className="font-medium text-ink">{v}</span>
  </div>
);

const StatusPill = ({ label, active }) => (
  <span className={`whitespace-nowrap rounded-pill px-2 py-1 text-[10px] font-medium sm:px-2.5 sm:text-[11px] ${active ? "bg-ink text-white" : "border border-border text-mute"}`}>{label}</span>
);

const VerifyVisual = () => (
  <div className="relative flex min-h-[400px] items-center justify-center" data-testid="showcase-verify-visual">
    <SampleTag />
    <div className="relative mt-6">
      <div aria-hidden="true" className="absolute inset-0 translate-x-6 translate-y-5 scale-[0.94] rounded-[22px] border border-border bg-white opacity-60 shadow-card" />
      <div aria-hidden="true" className="absolute inset-0 translate-x-3 translate-y-2.5 scale-[0.97] rounded-[22px] border border-border bg-white shadow-card" />
      <div className="fc-float relative w-[290px] rounded-[22px] border border-border bg-white p-5 shadow-float sm:w-[320px]">
        <p className="flex items-center gap-2 text-label text-mute">
          <span className="fc-orb flex h-6 w-6 items-center justify-center rounded-full" aria-hidden="true"><Check size={13} strokeWidth={3} className="text-ink" /></span>
          Payment record
        </p>
        <p className="mt-2 text-numeric font-medium text-ink">₹4,500.00</p>
        <div className="mt-2 divide-y divide-border border-t border-border">
          <Line k="Reference" v="UTR •••• •••• 4821" />
          <Line k="Source" v="UPI · sample file" />
          <Line k="Received" v="05 Dec, 09:42 IST" />
        </div>
        <div className="mt-3 flex items-center justify-center rounded-pill bg-surface-soft p-1.5" data-testid="showcase-verify-statuses">
          <div className="flex gap-1"><StatusPill label="VERIFIED" active /><StatusPill label="PENDING" /><StatusPill label="NEEDS REVIEW" /></div>
        </div>
      </div>
    </div>
  </div>
);

const Node = ({ icon: Icon, tone, label }) => (
  <span className="flex flex-col items-center gap-1.5">
    <span className={`flex h-11 w-11 items-center justify-center rounded-full shadow-card ${tone}`}><Icon size={18} aria-hidden="true" /></span>
    <span className="text-[10px] font-medium text-mute">{label}</span>
  </span>
);

const Row = ({ k, chip, tone }) => (
  <div className="flex items-center justify-between border-b border-border py-2.5 text-[12px] last:border-0">
    <span className="whitespace-nowrap pr-2 text-ink">{k}</span><span className="whitespace-nowrap"><Chip tone={tone}>{chip}</Chip></span>
  </div>
);

const ReconcileVisual = () => (
  <div className="relative flex min-h-[400px] items-center justify-center" data-testid="showcase-reconcile-visual">
    <SampleTag />
    <div className="relative mt-6 w-[270px] sm:w-[300px]">
      <div className="rounded-[22px] border border-border bg-white px-5 pb-4 pt-4 shadow-card [mask-image:linear-gradient(to_bottom,black_85%,transparent)]">
        <p className="text-small font-medium text-ink">Reconciliation</p>
        <div className="mt-[92px]">
          <Row k="Ref ••4821" chip="MATCHED" tone="lime" />
          <Row k="Ref ••1962" chip="DISCREPANCY" tone="purple" />
          <Row k="Ref ••5530" chip="AWAITING CONFIRMATION" tone="amber" />
        </div>
      </div>
      <div className="fc-float absolute -left-6 -right-6 top-11 flex items-center justify-between rounded-pill border border-border bg-white px-4 py-3 shadow-float sm:-left-10 sm:-right-10" data-testid="showcase-reconcile-flow">
        <Node icon={Smartphone} tone="bg-surface-soft text-ink" label="Payment source" />
        <span className="mb-5 h-0.5 flex-1 rounded-pill bg-lime" aria-hidden="true" />
        <Node icon={ArrowLeftRight} tone="fc-orb text-ink" label="Compare" />
        <span className="mb-5 h-0.5 flex-1 rounded-pill bg-lime" aria-hidden="true" />
        <Node icon={Landmark} tone="bg-ink text-lime" label="Lender ledger" />
      </div>
      <div className="fc-float absolute -bottom-14 -left-4 w-44 rounded-card border border-border bg-white p-3 shadow-float [animation-delay:1.2s] sm:-left-10" data-testid="showcase-reconcile-status">
        <p className="text-[11px] text-mute">Latest run</p>
        <p className="mt-0.5 flex items-center gap-2 text-small font-medium text-ink"><span className="h-2 w-2 rounded-full bg-lime" aria-hidden="true" /> 1 match to confirm</p>
      </div>
    </div>
  </div>
);

const Panel = ({ testId, visual, title, text }) => (
  <article data-testid={testId} className="overflow-hidden rounded-panel border border-border bg-surface px-6 pb-12 pt-4 sm:px-12">
    {visual}
    <div className="mx-auto mt-12 max-w-sm text-center">
      <h3 className="text-h3 font-medium text-ink">{title}</h3>
      <p className="mt-3 text-small leading-relaxed text-mute sm:text-body">{text}</p>
    </div>
  </article>
);

export const FeatureShowcase = () => (
  <section id="features" data-testid="landing-features-section" className="mx-auto w-full max-w-container px-gutter py-section">
    <div className="mx-auto max-w-2xl text-center">
      <div className="flex justify-center"><Eyebrow>Core features</Eyebrow></div>
      <h2 data-testid="landing-features-title" className="mx-auto mt-5 max-w-xl text-h2 font-medium tracking-tight text-ink">Powerful Verification. Clearer Decisions.</h2>
      <p className="mx-auto mt-5 max-w-lg text-small leading-relaxed text-mute sm:text-body">Bring payment information and lender records together to understand the true status of every borrower account.</p>
    </div>
    <div className="mt-14 grid gap-5 lg:grid-cols-2">
      <Panel testId="showcase-panel-verification" visual={<VerifyVisual />} title="Know Which Payments Are Verified" text="Validate payment records against available transaction evidence before making recovery decisions." />
      <Panel testId="showcase-panel-reconciliation" visual={<ReconcileVisual />} title="Find What Doesn't Match" text="Compare payment information with lender records and identify missing entries, amount differences, and unresolved discrepancies." />
    </div>
  </section>
);
