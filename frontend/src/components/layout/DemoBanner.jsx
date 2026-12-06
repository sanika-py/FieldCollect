import { SHELL } from "@/constants/testIds";

export const DemoBanner = () => (
  <div data-testid={SHELL.banner} className="bg-surface-soft">
    <p className="mx-auto max-w-container px-gutter py-1.5 text-center text-label font-medium text-ink">
      Demo mode — synthetic data
    </p>
  </div>
);
