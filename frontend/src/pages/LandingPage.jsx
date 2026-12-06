import "@/styles/landing.css";
import { LandingHeader } from "@/components/landing/LandingHeader";
import { LandingHero } from "@/components/landing/LandingHero";
import { ProblemSection } from "@/components/landing/ProblemSection";
import { WorkflowSection } from "@/components/landing/WorkflowSection";
import { FeatureSection } from "@/components/landing/FeatureSection";
import { DecisionSection } from "@/components/landing/DecisionSection";
import { AudienceSection } from "@/components/landing/AudienceSection";
import { TrustSection } from "@/components/landing/TrustSection";
import { LandingCTA } from "@/components/landing/LandingCTA";
import { LandingFooter } from "@/components/landing/LandingFooter";

export default function LandingPage() {
  return (
    <div className="fc-landing min-h-screen bg-white text-ink" data-testid="landing-page">
      <LandingHeader />
      <main>
        <LandingHero />
        <ProblemSection />
        <WorkflowSection />
        <FeatureSection />
        <DecisionSection />
        <AudienceSection />
        <TrustSection />
        <LandingCTA />
      </main>
      <LandingFooter />
    </div>
  );
}
