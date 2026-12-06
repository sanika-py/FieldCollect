import { Briefcase, Footprints, LayoutDashboard } from "lucide-react";
import { Section, SectionHeading } from "./shared";

const AUDIENCES = [
  { icon: LayoutDashboard, title: "Lending Operations", text: "Better visibility into payment verification and account exceptions." },
  { icon: Briefcase, title: "Collection Managers", text: "Clearer case priorities and evidence-based recovery decisions." },
  { icon: Footprints, title: "Field Recovery Agents", text: "Relevant borrower information and clearer assigned case instructions." },
];

export const AudienceSection = () => (
  <section data-testid="landing-audience-section" className="px-4 sm:px-6">
    <div className="mx-auto max-w-[1400px] rounded-panel bg-ink">
      <Section id="audience" className="text-white">
        <p className="inline-flex items-center gap-2 rounded-pill border fc-b-white-10 px-3 py-1 text-label font-medium uppercase tracking-[0.12em] text-white">
          <span className="h-1.5 w-1.5 rounded-full bg-lime" aria-hidden="true" /> Who it is for
        </p>
        <h2 data-testid="landing-audience-title" className="mt-5 max-w-3xl text-h2 font-medium tracking-tight">Built for the People Behind Responsible Recovery.</h2>
        <div className="mt-14 grid gap-5 md:grid-cols-3">
          {AUDIENCES.map(({ icon: Icon, title, text }, i) => (
            <article key={title} data-testid={`landing-audience-card-${i + 1}`} className="rounded-card border fc-b-white-10 fc-bg-white-5 p-7 transition-colors fc-hover-b-lime">
              <Icon size={22} strokeWidth={1.6} className="text-lime" aria-hidden="true" />
              <h3 className="mt-8 text-label font-medium uppercase tracking-[0.14em] fc-t-white-70">{title}</h3>
              <p className="mt-3 text-h3 font-medium leading-snug text-white">{text}</p>
            </article>
          ))}
        </div>
      </Section>
    </div>
  </section>
);
