import { useEffect } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import "@/styles/landing.css";
import { BrandMark } from "@/components/layout/BrandMark";
import { LandingFooter } from "./LandingFooter";
import { LOGIN_PATH, PillLink } from "./shared";

const Block = ({ heading, items }) => (
  <section className="border-t border-border pt-8">
    <h2 className="text-h3 font-medium text-ink">{heading}</h2>
    <ul className="mt-4 list-disc space-y-2 pl-5 text-body leading-relaxed text-mute">
      {items.map((t) => <li key={t}>{t}</li>)}
    </ul>
  </section>
);

export const LegalLayout = ({ testId, title, intro, sections }) => {
  useEffect(() => { window.scrollTo(0, 0); }, []);
  return (
    <div className="fc-landing min-h-screen bg-white text-ink" data-testid={testId}>
      <header className="px-4 pt-4">
        <div className="mx-auto flex h-16 max-w-[1120px] items-center justify-between rounded-pill bg-ink pl-5 pr-2 shadow-float">
          <Link to="/" className="fc-focus rounded-pill" data-testid="legal-brand-link" aria-label="FieldCollect home"><BrandMark /></Link>
          <PillLink to={LOGIN_PATH} data-testid="legal-sign-in-btn">Sign In</PillLink>
        </div>
      </header>
      <main className="mx-auto max-w-3xl px-gutter py-section">
        <Link to="/" data-testid="legal-back-link" className="fc-focus-dark inline-flex items-center gap-2 rounded-pill text-small text-mute hover:text-ink">
          <ArrowLeft size={16} aria-hidden="true" /> Back to home
        </Link>
        <h1 data-testid={`${testId}-title`} className="mt-8 text-display font-medium tracking-tight text-ink">{title}</h1>
        <p data-testid={`${testId}-draft-note`} className="mt-6 rounded-card bg-lime-soft px-5 py-4 text-small text-ink">
          Draft for the FieldCollect MVP. Last updated 6 December 2026. This is a plain-language summary, not legal advice, and should be reviewed by a qualified lawyer before real use.
        </p>
        <p className="mt-8 text-body leading-relaxed text-mute md:text-[17px]">{intro}</p>
        <div className="mt-12 space-y-10">{sections.map((s) => <Block key={s.heading} {...s} />)}</div>
      </main>
      <LandingFooter base="/" />
    </div>
  );
};
