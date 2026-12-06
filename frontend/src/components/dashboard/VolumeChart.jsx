import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { DASH } from "@/constants/testIds";
import { formatDate, formatPaise } from "@/utils/format";

const SERIES = [
  { key: "verified_paise", label: "Verified", color: "var(--color-key-lime)", swatch: "bg-lime" },
  { key: "pending_paise", label: "Pending confirmation", color: "var(--color-chart-purple)", swatch: "bg-chart-purple" },
  { key: "attention_paise", label: "Needs attention", color: "var(--color-chart-amber)", swatch: "bg-chart-amber" },
];
const TICK = { fill: "var(--color-text-muted)", fontSize: 12 };
const rupees = (paise) => `₹${Math.round(paise / 100).toLocaleString("en-IN")}`;

export const VolumeChart = ({ weeks }) => {
  const empty = weeks.length < 2;
  const data = weeks.map((w) => ({ ...w, label: formatDate(w.week_start).slice(0, 6) }));
  return (
    <article data-testid={DASH.chart} className="space-y-4 rounded-card border bg-white p-5 shadow-card">
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-h3 text-ink">Verified payment volume</h2>
        {!empty && <p data-testid={DASH.chartRange} className="text-label text-mute">Weekly, {formatDate(weeks[0].week_start)} to {formatDate(weeks[weeks.length - 1].week_start)}</p>}
      </header>
      <ul data-testid={DASH.chartLegend} className="flex flex-wrap gap-x-5 gap-y-2">
        {SERIES.map((s) => <li key={s.key} className="flex items-center gap-2 text-small text-ink"><span className={`h-3 w-3 rounded-pill ${s.swatch}`} aria-hidden="true" />{s.label}</li>)}
      </ul>
      {empty ? <p data-testid={DASH.chartEmpty} className="py-10 text-small text-mute">The chart appears once payments span at least two weeks.</p> : (
        <div className="h-64 w-full" role="img" aria-label="Line chart of weekly payment volume in rupees by verification outcome">
          <ResponsiveContainer width="100%" height="100%" minWidth={0} initialDimension={{ width: 1, height: 1 }}>
            <LineChart data={data} margin={{ top: 8, right: 12, bottom: 24, left: 16 }}>
              <CartesianGrid stroke="var(--color-border)" vertical={false} />
              <XAxis dataKey="label" tick={TICK} tickLine={false} axisLine={{ stroke: "var(--color-border)" }} interval="preserveStartEnd" label={{ value: "Week starting", position: "insideBottom", offset: -14, fill: "var(--color-text-muted)", fontSize: 12 }} />
              <YAxis tick={TICK} tickLine={false} axisLine={false} width={76} tickFormatter={rupees} label={{ value: "Payment volume (₹)", angle: -90, position: "insideLeft", offset: -2, fill: "var(--color-text-muted)", fontSize: 12, style: { textAnchor: "middle" } }} />
              <Tooltip itemStyle={{ color: "var(--color-ink)" }} labelStyle={{ color: "var(--color-ink)" }} formatter={(v, name) => [formatPaise(v), name]} labelFormatter={(_, p) => `Week of ${formatDate(p?.[0]?.payload?.week_start)}`} />
              {SERIES.map((s) => <Line key={s.key} name={s.label} dataKey={s.key} stroke={s.color} strokeWidth={s.key === "verified_paise" ? 3 : 2} dot={{ r: 3, stroke: "var(--color-ink)", strokeWidth: 1, fill: s.color }} isAnimationActive={false} />)}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </article>
  );
};
