import { AlertTriangle, ClipboardList, Compass, History, Scale, ShieldCheck, UserRound } from "lucide-react";
import { Chip, Section, SectionHeading } from "./shared";

const Row = ({ left, right }) => (
  <div className="flex items-center justify-between rounded-control bg-white px-3 py-2 text-label text-ink">
    <span>{left}</span>{right}
  </div>
);

const FEATURES = [
  { icon: UserRound, title: "Borrower 360° View", text: "Access borrower details, loan information, EMI schedules, and relevant payment history.",
    ui: [<Row key="a" left="EMI 4 of 12" right={<Chip tone="lime">Paid</Chip>} />, <Row key="b" left="EMI 5 of 12" right={<Chip>Due</Chip>} />] },
  { icon: ShieldCheck, title: "Transaction Verification", text: "Validate payment records using deterministic verification rules and recorded evidence.",
    ui: [<Row key="a" left="Reference format" right={<Chip tone="lime">Pass</Chip>} />, <Row key="b" left="Source freshness" right={<Chip tone="amber">Stale</Chip>} />] },
  { icon: Scale, title: "Payment Reconciliation", text: "Compare available payment records against lender ledger information.",
    ui: [<Row key="a" left="Source ₹4,500.00" right={<Chip tone="lime">Matched</Chip>} />, <Row key="b" left="Ledger ₹4,500.00" right={<Chip tone="lime">Matched</Chip>} />] },
  { icon: AlertTriangle, title: "Exception Detection", text: "Identify missing ledger entries, amount differences, duplicate references, and stale information.",
    ui: [<Row key="a" left="Duplicate reference" right={<Chip tone="purple">Open</Chip>} />, <Row key="b" left="Missing ledger entry" right={<Chip tone="purple">Open</Chip>} />] },
  { icon: Compass, title: "Recovery Recommendations", text: "Support RECOVER, HOLD, and INVESTIGATE decisions using available verified information.",
    ui: [<Row key="a" left="Rule-based result" right={<Chip tone="amber">HOLD</Chip>} />, <Row key="b" left="Manager approval" right={<Chip>Pending</Chip>} />] },
  { icon: History, title: "Audit Trail", text: "Maintain a traceable record of important verification, reconciliation, and recovery activities.",
    ui: [<Row key="a" left="Reconciliation run" right={<Chip>Logged</Chip>} />, <Row key="b" left="Override with reason" right={<Chip>Logged</Chip>} />] },
];

export const FeatureSection = () => (
  <Section id="features" testId="landing-features-section">
    <SectionHeading eyebrow="Core features" title="Everything You Need for Verification-First Recovery." testId="landing-features-title" />
    <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {FEATURES.map(({ icon: Icon, title, text, ui }, i) => (
        <article key={title} data-testid={`landing-feature-card-${i + 1}`} className="fc-lift flex flex-col rounded-card border border-border bg-white p-6">
          <span className="flex h-11 w-11 items-center justify-center rounded-pill bg-lime-soft text-ink"><Icon size={19} strokeWidth={1.7} aria-hidden="true" /></span>
          <h3 className="mt-6 text-[20px] font-medium leading-tight text-ink">{title}</h3>
          <p className="mt-2 text-small leading-relaxed text-mute">{text}</p>
          <div className="mt-6 space-y-2 rounded-card bg-surface-soft p-3" aria-hidden="true">{ui}</div>
        </article>
      ))}
    </div>
    <p className="mt-8 flex items-center gap-2 text-small text-mute">
      <ClipboardList size={16} aria-hidden="true" /> Interface details above are illustrative.
    </p>
  </Section>
);
