import { PROFILE } from "@/constants/testIds";

export const Panel = ({ id, title, note, children }) => (
  <section data-testid={PROFILE.panel(id)} aria-labelledby={`panel-title-${id}`} className="rounded-panel bg-surface p-6 sm:p-8">
    <div className="mb-6 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
      <h2 id={`panel-title-${id}`} className="text-h3 text-ink">{title}</h2>
      {note && <p className="text-label text-mute">{note}</p>}
    </div>
    {children}
  </section>
);

export const Empty = ({ children }) => <p className="rounded-card border bg-white p-5 text-small text-mute">{children}</p>;

export const Figure = ({ label, children, testId, extra }) => (
  <div data-testid={testId}>
    <p className="text-label text-mute">{label}</p>
    <p className="mt-1 text-numeric text-ink">{children}</p>
    {extra}
  </div>
);
