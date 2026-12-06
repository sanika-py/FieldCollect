import { Section, SectionHeading } from "./shared";

const STAGES = [
  { n: "01", title: "Ingest", text: "Import lender-authorised payment and repayment information through supported sample files." },
  { n: "02", title: "Verify", text: "Validate transaction references, amounts, source information, freshness, and evidence." },
  { n: "03", title: "Reconcile", text: "Compare payment information against available lender ledger records and identify discrepancies." },
  { n: "04", title: "Recommend", text: "Generate a rule-based recommendation:", tags: ["RECOVER", "HOLD", "INVESTIGATE"] },
];

const Stage = ({ n, title, text, tags, last }) => (
  <li className="relative flex gap-5 pb-10 last:pb-0 lg:block lg:pb-0">
    {!last && <span aria-hidden="true" className="absolute left-6 top-12 h-full w-px bg-border lg:left-12 lg:top-6 lg:h-px lg:w-[calc(100%-24px)]" />}
    <span className="relative z-10 flex h-12 w-12 shrink-0 items-center justify-center rounded-pill bg-ink text-small font-medium text-lime">{n}</span>
    <div className="lg:mt-8 lg:pr-6">
      <h3 className="text-h3 font-medium text-ink">{title}</h3>
      <p className="mt-2 text-body leading-relaxed text-mute">{text}</p>
      {tags && (
        <div className="mt-3 flex flex-wrap gap-2">
          {tags.map((t) => <span key={t} className="rounded-pill border border-border bg-white px-3 py-1 text-label font-medium text-ink">{t}</span>)}
        </div>
      )}
    </div>
  </li>
);

export const WorkflowSection = () => (
  <section id="how-it-works" data-testid="landing-workflow-section" className="bg-surface">
    <Section className="!py-section">
      <SectionHeading
        eyebrow="How it works"
        title="From Payment Data to Responsible Decisions."
        intro="Four deterministic stages turn raw payment records into a recommendation a person can review."
        testId="landing-workflow-title"
      />
      <ol className="mt-16 grid lg:grid-cols-4" data-testid="landing-workflow-stages">
        {STAGES.map((s, i) => <Stage key={s.n} {...s} last={i === STAGES.length - 1} />)}
      </ol>
    </Section>
  </section>
);
