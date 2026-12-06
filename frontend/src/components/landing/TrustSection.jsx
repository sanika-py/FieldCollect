import { Building2, FileCheck2, ListChecks, ScrollText, UserCheck, Users } from "lucide-react";
import { Section, SectionHeading } from "./shared";

const POINTS = [
  { icon: Users, title: "Role-based access", text: "Admins, managers and agents each see only what their role allows." },
  { icon: Building2, title: "Organisation-level separation", text: "Each organisation's records are kept apart from every other organisation." },
  { icon: ScrollText, title: "Recorded activity", text: "Important verification, reconciliation and recovery actions are logged." },
  { icon: FileCheck2, title: "Evidence-backed verification", text: "Every verification result keeps the checks and evidence behind it." },
  { icon: ListChecks, title: "Rule-based recommendations", text: "Fixed, versioned rules decide the suggestion. No AI makes financial decisions." },
  { icon: UserCheck, title: "Human review", text: "Important decisions need a manager's approval, and overrides need a written reason." },
];

const LIMITS = [
  "Uses synthetic sample files, with no live bank, UPI, NACH or lender connections.",
  "Never collects money or contacts borrowers on its own.",
  "Does not replace the lender's core banking or loan management system.",
];

export const TrustSection = () => (
  <Section id="trust" testId="landing-trust-section">
    <SectionHeading eyebrow="Trust and transparency" title="Designed Around Traceability and Control." testId="landing-trust-title" />
    <div className="mt-14 grid gap-x-10 gap-y-10 sm:grid-cols-2 lg:grid-cols-3">
      {POINTS.map(({ icon: Icon, title, text }, i) => (
        <div key={title} data-testid={`landing-trust-point-${i + 1}`} className="flex gap-4 border-t border-border pt-6">
          <Icon size={20} strokeWidth={1.6} className="mt-0.5 shrink-0 text-ink" aria-hidden="true" />
          <div>
            <h3 className="text-body font-medium text-ink">{title}</h3>
            <p className="mt-1.5 text-small leading-relaxed text-mute">{text}</p>
          </div>
        </div>
      ))}
    </div>
    <div data-testid="landing-trust-limits" className="mt-14 rounded-panel border border-border bg-surface p-8">
      <p className="text-small font-medium text-ink">What FieldCollect does not do</p>
      <ul className="mt-4 grid gap-3 md:grid-cols-3">
        {LIMITS.map((l) => <li key={l} className="text-small leading-relaxed text-mute">{l}</li>)}
      </ul>
    </div>
  </Section>
);
