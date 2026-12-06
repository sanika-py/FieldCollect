import { GitCompareArrows, ListX, Unplug } from "lucide-react";
import { Section, SectionHeading } from "./shared";

const PROBLEMS = [
  { icon: Unplug, title: "Disconnected Payment Records", text: "Payment information may exist across different authorised sources." },
  { icon: GitCompareArrows, title: "Ledger Mismatches", text: "A payment can be reported as successful while lender ledger confirmation is still pending." },
  { icon: ListX, title: "Incorrect Recovery Prioritisation", text: "Acting on incomplete or outdated information can result in unnecessary follow-ups and operational waste." },
];

export const ProblemSection = () => (
  <Section id="problem" testId="landing-problem-section">
    <SectionHeading eyebrow="The problem" title="Recovery Decisions Need Verified Information." testId="landing-problem-title" />
    <div className="mt-14 grid gap-5 md:grid-cols-3">
      {PROBLEMS.map(({ icon: Icon, title, text }, i) => (
        <article key={title} data-testid={`landing-problem-card-${i + 1}`} className="fc-lift rounded-panel border border-border bg-surface p-8">
          <div className="flex items-center justify-between">
            <span className="flex h-12 w-12 items-center justify-center rounded-pill bg-white text-ink shadow-nav"><Icon size={20} strokeWidth={1.6} aria-hidden="true" /></span>
            <span className="text-label font-medium text-mute">0{i + 1}</span>
          </div>
          <h3 className="mt-10 text-h3 font-medium text-ink">{title}</h3>
          <p className="mt-3 text-body leading-relaxed text-mute">{text}</p>
        </article>
      ))}
    </div>
  </Section>
);
