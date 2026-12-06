import { Activity, AlertCircle, CheckCircle2, ClipboardCheck, Eye, Scale, Search, ShieldCheck } from "lucide-react";
import { DashboardShowcase } from "./DashboardShowcase";
import { Eyebrow } from "./shared";

const LEFT = [
  { key: "visibility", icon: Eye, badge: CheckCircle2, title: "Verified Visibility", text: "See payment and verification status before taking action." },
  { key: "discrepancy", icon: Search, badge: AlertCircle, title: "Discrepancy Detection", text: "Identify payment mismatches and unresolved ledger entries." },
];
const RIGHT = [
  { key: "decisions", icon: ShieldCheck, badge: Scale, title: "Responsible Decisions", text: "Support Recover, Hold, or Investigate decisions using available evidence." },
  { key: "traceability", icon: ClipboardCheck, badge: Activity, title: "Complete Traceability", text: "Keep important verification and recovery activities auditable." },
];

const Benefit = ({ k, icon: Icon, badge: Badge, title, text }) => (
  <article data-testid={`why-card-${k}`} className="fc-lift flex flex-1 flex-col rounded-panel border border-border bg-surface p-7 sm:p-8">
    <div className="relative h-16 w-16" aria-hidden="true">
      <span className="flex h-16 w-16 items-center justify-center rounded-full bg-lime"><Icon size={26} strokeWidth={1.8} className="text-ink" /></span>
      <span className="absolute -bottom-1 -right-2 flex h-8 w-8 items-center justify-center rounded-full border border-border bg-white shadow-nav"><Badge size={15} className="text-ink" /></span>
    </div>
    <h3 className="mt-auto pt-10 text-[20px] font-medium leading-tight text-ink">{title}</h3>
    <p className="mt-2 text-small leading-relaxed text-mute">{text}</p>
  </article>
);

const Column = ({ items }) => (
  <div className="flex h-full flex-col gap-5">{items.map(({ key, ...b }) => <Benefit key={key} k={key} {...b} />)}</div>
);

export const WhyTeamsSection = () => (
  <section id="why" data-testid="landing-why-section" className="mx-auto w-full max-w-container px-gutter pb-section">
    <div className="mx-auto max-w-2xl text-center">
      <div className="flex justify-center"><Eyebrow>Why FieldCollect</Eyebrow></div>
      <h2 data-testid="landing-why-title" className="mt-5 text-h2 font-medium tracking-tight text-ink">Why Teams Choose FieldCollect</h2>
    </div>
    <div className="mt-14 grid gap-5 md:grid-cols-2 lg:grid-cols-[1fr_2.2fr_1fr]">
      <div className="min-w-0 md:col-span-2 lg:order-2 lg:col-span-1"><DashboardShowcase /></div>
      <div className="min-w-0 lg:order-1"><Column items={LEFT} /></div>
      <div className="min-w-0 lg:order-3"><Column items={RIGHT} /></div>
    </div>
  </section>
);
