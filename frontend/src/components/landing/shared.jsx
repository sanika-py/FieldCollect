import { Link } from "react-router-dom";

export const LOGIN_PATH = "/login";
export const APP_ENTRY_PATH = "/login";

export const NAV_LINKS = [
  { id: "overview", label: "Overview" },
  { id: "how-it-works", label: "How It Works" },
  { id: "features", label: "Features" },
  { id: "benefits", label: "Benefits" },
];

const PILL = "fc-focus inline-flex h-12 items-center justify-center gap-2 rounded-pill px-6 text-small font-medium transition-colors";
const VARIANTS = {
  lime: "bg-lime text-ink hover:bg-lime-hover",
  ink: "bg-ink text-white fc-hover-ink",
  outline: "border fc-b-ink-15 bg-white text-ink",
  ghostDark: "border fc-b-white-25 text-white",
};

export const PillLink = ({ to, href, variant = "lime", className = "", children, ...rest }) => {
  const cls = `${PILL} ${VARIANTS[variant]} ${className}`;
  if (to) return <Link to={to} className={cls} {...rest}>{children}</Link>;
  return <a href={href} className={cls} {...rest}>{children}</a>;
};

export const Eyebrow = ({ children }) => (
  <p className="inline-flex items-center gap-2 rounded-pill border border-border bg-white px-3 py-1 text-label font-medium uppercase tracking-[0.12em] text-ink">
    <span className="h-1.5 w-1.5 rounded-full bg-lime" aria-hidden="true" />
    {children}
  </p>
);

export const SectionHeading = ({ eyebrow, title, intro, testId }) => (
  <div className="max-w-3xl space-y-5">
    <Eyebrow>{eyebrow}</Eyebrow>
    <h2 data-testid={testId} className="text-h2 font-medium tracking-tight text-ink">{title}</h2>
    {intro && <p className="text-body leading-relaxed text-mute md:text-[17px]">{intro}</p>}
  </div>
);

export const Section = ({ id, className = "", children, testId }) => (
  <section id={id} data-testid={testId} className={`mx-auto w-full max-w-container px-gutter py-section ${className}`}>
    {children}
  </section>
);

export const Chip = ({ tone = "neutral", children }) => {
  const tones = {
    lime: "bg-lime-soft text-ink",
    amber: "fc-amber-chip text-ink",
    purple: "fc-purple-chip text-chart-purple",
    neutral: "bg-surface-soft text-ink",
    ink: "bg-ink text-white",
  };
  return <span className={`inline-flex items-center rounded-pill px-2.5 py-0.5 text-label font-medium ${tones[tone]}`}>{children}</span>;
};
