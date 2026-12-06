import { CircleCheck, PauseCircle, SearchCheck } from "lucide-react";
import { Section, SectionHeading } from "./shared";

const DECISIONS = [
  { key: "recover", icon: CircleCheck, label: "RECOVER", text: "Available evidence supports proceeding with the permitted recovery workflow.", tone: "bg-lime-soft fc-b-lime", badge: "bg-lime text-ink" },
  { key: "hold", icon: PauseCircle, label: "HOLD", text: "A payment or important account detail requires confirmation before recovery proceeds.", tone: "fc-amber-soft", badge: "fc-amber-chip text-ink" },
  { key: "investigate", icon: SearchCheck, label: "INVESTIGATE", text: "A discrepancy or insufficient evidence requires further review.", tone: "fc-purple-soft", badge: "fc-purple-chip text-chart-purple" },
];

export const DecisionSection = () => (
  <Section id="benefits" testId="landing-decision-section">
    <SectionHeading
      eyebrow="Decision support"
      title="Not Every Overdue-Looking Account Needs Recovery."
      intro="FieldCollect is a decision-support platform, not an autonomous debt collector. It suggests the next permissible step; a person reviews it and acts."
      testId="landing-decision-title"
    />
    <div className="mt-14 grid gap-5 lg:grid-cols-3">
      {DECISIONS.map(({ key, icon: Icon, label, text, tone, badge }) => (
        <article key={key} data-testid={`landing-decision-${key}`} className={`fc-lift rounded-panel border p-8 sm:p-10 ${tone}`}>
          <span className={`inline-flex items-center gap-2 rounded-pill px-4 py-1.5 text-small font-medium tracking-wide ${badge}`}>
            <Icon size={16} aria-hidden="true" /> {label}
          </span>
          <p className="mt-10 text-h3 font-medium text-ink">{text}</p>
        </article>
      ))}
    </div>
    <p data-testid="landing-decision-note" className="mt-8 max-w-3xl text-small leading-relaxed text-mute">
      Inside the app, the RECOVER outcome is labelled Proceed, and the rules can also return Review, Wait or Refresh data. Every recommendation shows its reasons, evidence and data freshness.
    </p>
  </Section>
);
