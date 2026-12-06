import { Activity, AlertCircle, CheckCircle2, ClipboardCheck, Eye, Scale, Search, ShieldCheck } from "lucide-react";
import { DashboardShowcase } from "./DashboardShowcase";

const LEFT = [
  { key: "visibility", icon: Eye, badge: CheckCircle2, title: "Verified Visibility", text: "See payment and verification status before taking action." },
  { key: "discrepancy", icon: Search, badge: AlertCircle, title: "Discrepancy Detection", text: "Identify payment mismatches and unresolved ledger entries." },
];
const RIGHT = [
  { key: "decisions", icon: ShieldCheck, badge: Scale, title: "Responsible Decisions", text: "Support Recover, Hold, or Investigate decisions using available evidence." },
  { key: "traceability", icon: ClipboardCheck, badge: Activity, title: "Complete Traceability", text: "Keep important verification and recovery activities auditable." },
];

const Benefit = ({ k, icon: Icon, badge: Badge, title, text }) => (
  <article data-testid={`why-card-${k}`} className="fc-lift flex flex-col items-center rounded-panel border border-border bg-surface px-7 py-10 text-center">
    <div className="relative h-16 w-16" aria-hidden="true">
      <span className="fc-orb flex h-16 w-16 items-center justify-center rounded-full"><Icon size={26} strokeWidth={1.9} className="text-ink" /></span>
      <span className="absolute -right-2.5 -top-2 flex h-7 w-7 items-center justify-center rounded-full bg-white shadow-card"><Badge size={14} className="text-ink" /></span>
    </div>
    <h3 className="mt-7 text-[20px] font-medium leading-tight text-ink">{title}</h3>
    <p className="mx-auto mt-2 max-w-[220px] text-small leading-relaxed text-mute">{text}</p>
  </article>
);

const Column = ({ items, className = "" }) => (
  <div className={`flex min-w-0 flex-col gap-4 ${className}`}>{items.map(({ key, ...b }) => <Benefit key={key} k={key} {...b} />)}</div>
);

const Heading = ({ className }) => (
  <h2 data-testid="landing-why-title" className={`mx-auto max-w-sm text-center text-h2 font-medium tracking-tight text-ink ${className}`}>Why Teams Choose FieldCollect</h2>
);

export const WhyTeamsSection = () => (
  <section id="why" data-testid="landing-why-section" className="mx-auto w-full max-w-container px-gutter pb-section">
    <Heading className="mb-12 lg:hidden" />
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-[1fr_1.7fr_1fr] lg:items-start">
      <Column items={LEFT} className="lg:order-1 lg:pt-56" />
      <div className="min-w-0 md:order-first md:col-span-2 lg:order-2 lg:col-span-1">
        <Heading className="mb-12 hidden lg:block" />
        <DashboardShowcase />
      </div>
      <Column items={RIGHT} className="lg:order-3" />
    </div>
  </section>
);
