import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import { DASH } from "@/constants/testIds";
import { Sparkline } from "./Sparkline";

export const KpiCard = ({ id, label, kpi, hint }) => (
  <article data-testid={DASH.kpi(id)} className="flex min-h-[148px] flex-col justify-between gap-4 rounded-card border bg-white p-5 shadow-card">
    <p className="text-label text-mute">{label}</p>
    <div className="flex items-end justify-between gap-3">
      <div className="space-y-2">
        <p data-testid={DASH.kpiValue(id)} className="text-numeric font-medium text-ink">{kpi.value.toLocaleString("en-IN")}</p>
        {kpi.percent_change !== null && (
          <span data-testid={DASH.kpiChip(id)} className="inline-flex items-center gap-1 rounded-pill bg-lime-soft px-3 py-1 text-label text-ink">
            {kpi.percent_change >= 0 ? <ArrowUpRight size={14} aria-hidden="true" /> : <ArrowDownRight size={14} aria-hidden="true" />}
            {Math.abs(kpi.percent_change)}% vs last month
          </span>
        )}
      </div>
      {kpi.series && <Sparkline points={kpi.series} testId={DASH.kpiSpark(id)} />}
    </div>
    <p className="text-label text-mute">{hint}</p>
  </article>
);
