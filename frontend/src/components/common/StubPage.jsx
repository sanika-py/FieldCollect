import { PAGE } from "@/constants/testIds";

export const StubPage = ({ pageKey, title, description, plannedStep }) => (
  <section data-testid={PAGE.root(pageKey)} className="space-y-8">
    <div className="max-w-2xl space-y-3">
      <h1 data-testid={PAGE.title(pageKey)} className="text-h2 text-ink">
        {title}
      </h1>
      <p className="text-body text-mute">{description}</p>
    </div>
    <div data-testid={PAGE.notice(pageKey)} className="rounded-card border bg-white p-6 shadow-card sm:p-8">
      <p className="text-label font-medium text-mute">Not built yet</p>
      <p className="mt-2 text-body text-ink">
        This screen is a placeholder. It has no data and no actions. Planned for {plannedStep}.
      </p>
    </div>
  </section>
);
