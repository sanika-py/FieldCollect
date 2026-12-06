import { ArrowDown } from "lucide-react";
import { LandingDashboardPreview } from "./LandingDashboardPreview";
import { Eyebrow, LOGIN_PATH, PillLink } from "./shared";

export const LandingHero = () => (
  <section id="overview" data-testid="landing-hero" className="relative overflow-hidden pb-section pt-36 sm:pt-44">
    <div className="fc-grid-bg pointer-events-none absolute inset-x-0 top-0 h-[520px] opacity-60 [mask-image:linear-gradient(to_bottom,black,transparent)]" aria-hidden="true" />
    <div className="relative mx-auto max-w-container px-gutter text-center">
      <div className="fc-rise flex justify-center"><Eyebrow>Verification-first recovery</Eyebrow></div>
      <h1 data-testid="landing-hero-title" className="fc-rise fc-rise-1 mx-auto mt-6 max-w-4xl text-display font-medium tracking-tight text-ink">
        Know What&apos;s Actually Overdue.
      </h1>
      <p className="fc-rise fc-rise-1 mx-auto mt-6 max-w-2xl text-h3 font-medium fc-t-ink-80">
        Verify every payment. Reconcile every discrepancy. Make responsible recovery decisions.
      </p>
      <p className="fc-rise fc-rise-2 mx-auto mt-5 max-w-2xl text-body leading-relaxed text-mute md:text-[17px]">
        FieldCollect helps lending and collections teams verify borrower payment information against lender-authorised records before initiating recovery action.
      </p>
      <div className="fc-rise fc-rise-2 mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
        <PillLink href="#how-it-works" variant="ink" data-testid="landing-hero-explore-btn">
          Explore Platform <ArrowDown size={16} aria-hidden="true" />
        </PillLink>
        <PillLink to={LOGIN_PATH} variant="outline" data-testid="landing-hero-sign-in-btn">Sign In</PillLink>
      </div>
      <LandingDashboardPreview />
    </div>
  </section>
);
