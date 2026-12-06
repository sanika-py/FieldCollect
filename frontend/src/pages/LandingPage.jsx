import { useEffect } from "react";
import { useLocation } from "react-router-dom";
import "@/styles/landing.css";
import { LandingHeader } from "@/components/landing/LandingHeader";
import { LandingHero } from "@/components/landing/LandingHero";
import { ProblemSection } from "@/components/landing/ProblemSection";
import { WorkflowSection } from "@/components/landing/WorkflowSection";
import { FeatureShowcase } from "@/components/landing/FeatureShowcase";
import { WhyTeamsSection } from "@/components/landing/WhyTeamsSection";
import { DecisionSection } from "@/components/landing/DecisionSection";
import { AudienceSection } from "@/components/landing/AudienceSection";
import { TrustSection } from "@/components/landing/TrustSection";
import { DemoRequestSection } from "@/components/landing/DemoRequestSection";
import { LandingCTA } from "@/components/landing/LandingCTA";
import { LandingFooter } from "@/components/landing/LandingFooter";

export default function LandingPage() {
  const { hash } = useLocation();
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView();
  }, [hash]);
  return (
    <div className="fc-landing min-h-screen bg-white text-ink" data-testid="landing-page">
      <LandingHeader />
      <main>
        <LandingHero />
        <ProblemSection />
        <WorkflowSection />
        <FeatureShowcase />
        <WhyTeamsSection />
        <DecisionSection />
        <AudienceSection />
        <TrustSection />
        <DemoRequestSection />
        <LandingCTA />
      </main>
      <LandingFooter />
    </div>
  );
}
