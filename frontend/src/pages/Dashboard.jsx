import { useIsFetching } from "@tanstack/react-query";
import { Loader2, RefreshCw } from "lucide-react";
import { PillButton } from "@/components/common/PillButton";
import { KpiCard } from "@/components/dashboard/KpiCard";
import { AttentionCard, OperationalSummary, RecentVerifications } from "@/components/dashboard/Panels";
import { VolumeChart } from "@/components/dashboard/VolumeChart";
import { DASH } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { useDashboardSummary } from "@/hooks/useDashboard";

const initials = (name = "") => name.split(" ").map((p) => p[0]).slice(0, 2).join("").toUpperCase();

export default function Dashboard() {
  const { user } = useAuth();
  const { data, isLoading, isError, refetch } = useDashboardSummary();
  const fetching = useIsFetching({ queryKey: ["dashboard-summary"] }) > 0;
  return (
    <section data-testid={DASH.page} className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 data-testid={DASH.greeting} className="text-h2 text-ink">Hello, {user?.full_name?.split(" ")[1] || user?.full_name?.split(" ")[0] || "there"}</h1>
        <div className="flex items-center gap-3">
          <PillButton data-testid={DASH.refresh} variant="secondary" onClick={() => refetch()} disabled={fetching}>
            {fetching ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <RefreshCw size={16} aria-hidden="true" />}Refresh
          </PillButton>
          <span data-testid={DASH.profileChip} className="inline-flex items-center gap-2 rounded-pill border bg-white py-1 pl-1 pr-4 text-small text-ink">
            <span className="flex h-8 w-8 items-center justify-center rounded-pill bg-ink text-label text-white" aria-hidden="true">{initials(user?.full_name)}</span>{user?.full_name} · {user?.role?.toLowerCase()}
          </span>
        </div>
      </div>
      {isLoading && <p data-testid={DASH.loading} role="status" className="text-small text-mute">Loading the dashboard…</p>}
      {isError && <div data-testid={DASH.error} role="alert" className="space-y-3"><p className="text-small text-ink">The dashboard could not be loaded.</p><PillButton data-testid={DASH.retry} variant="secondary" onClick={() => refetch()}>Try again</PillButton></div>}
      {data && (
        <>
          <div className="grid gap-5 md:grid-cols-3">
            <KpiCard id="verified" label="Verified transactions this month" kpi={data.kpis.verified_this_month} hint={`${data.payments.verified} verified of ${data.payments.total} payments in total`} />
            <KpiCard id="exceptions" label="Open reconciliation exceptions" kpi={data.kpis.open_exceptions} hint="Source and lender ledger disagree" />
            <KpiCard id="holds" label="Recovery actions on hold" kpi={data.kpis.actions_on_hold} hint="Held until a manager releases them" />
          </div>
          <VolumeChart weeks={data.volume_series} />
          <div className="grid gap-5 lg:grid-cols-2"><AttentionCard data={data.accounts_needing_attention} /><RecentVerifications items={data.recent_verifications} /></div>
          <OperationalSummary d={data} />
        </>
      )}
    </section>
  );
}
