import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { LOGIN_PATH } from "./shared";

const BTN = "fc-focus-dark inline-flex h-12 items-center justify-center gap-2 rounded-pill px-6 text-small font-medium transition-colors";

export const LandingCTA = () => (
  <section data-testid="landing-cta-section" className="mx-auto w-full max-w-container px-gutter pb-section">
    <div className="relative overflow-hidden rounded-panel bg-lime px-8 py-16 sm:px-14 sm:py-20">
      <svg aria-hidden="true" viewBox="0 0 400 200" className="pointer-events-none absolute -right-10 bottom-0 w-[420px] fc-wave">
        <path d="M0 60c60-50 120-50 180 0s120 50 220 0" stroke="currentColor" strokeWidth="14" fill="none" strokeLinecap="round" />
        <path d="M0 120c60-50 120-50 180 0s120 50 220 0" stroke="currentColor" strokeWidth="14" fill="none" strokeLinecap="round" />
        <path d="M0 180c60-50 120-50 180 0s120 50 220 0" stroke="currentColor" strokeWidth="14" fill="none" strokeLinecap="round" />
      </svg>
      <div className="relative max-w-2xl">
        <h2 data-testid="landing-cta-title" className="text-h2 font-medium tracking-tight text-ink">Make Every Recovery Decision Count.</h2>
        <p className="mt-4 text-body fc-t-ink-80 md:text-[17px]">Start with verified information, not assumptions.</p>
        <div className="mt-9 flex flex-col gap-3 sm:flex-row">
          <Link to={LOGIN_PATH} data-testid="landing-cta-access-btn" className={`${BTN} bg-ink text-white fc-hover-ink`}>
            Access FieldCollect <ArrowRight size={16} aria-hidden="true" />
          </Link>
          <a href="#features" data-testid="landing-cta-features-btn" className={`${BTN} border fc-b-ink-25 text-ink fc-hover-white-40`}>
            Explore Features
          </a>
        </div>
      </div>
    </div>
  </section>
);
