export const Sparkline = ({ points, testId }) => {
  const max = Math.max(...points, 1);
  const w = 96;
  const h = 32;
  const path = points.map((p, i) => `${i === 0 ? "M" : "L"}${((i / (points.length - 1)) * w).toFixed(1)},${(h - 3 - (p / max) * (h - 6)).toFixed(1)}`).join(" ");
  return (
    <svg data-testid={testId} viewBox={`0 0 ${w} ${h}`} width={w} height={h} role="img" aria-label={`Trend over ${points.length} weeks`} className="shrink-0">
      <path d={path} fill="none" stroke="var(--color-ink)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  );
};
