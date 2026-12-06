import { useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { BorrowerFilters } from "@/components/borrowers/BorrowerFilters";
import { borrowerColumns } from "@/components/borrowers/borrowerColumns";
import { DataTable } from "@/components/common/DataTable";
import { PillButton } from "@/components/common/PillButton";
import { BORROWERS } from "@/constants/testIds";
import { useBorrowerList } from "@/hooks/useBorrowers";

const PAGE_SIZE = 5;
const NO_FILTERS = { status: "", dpd_bucket: "", verification: "", agent: "" };

export default function Borrowers() {
  const [search, setSearch] = useState("");
  const [q, setQ] = useState("");
  const [filters, setFilters] = useState(NO_FILTERS);
  const [page, setPage] = useState(0);

  const appliedQ = useRef("");
  useEffect(() => {
    const timer = setTimeout(() => {
      const next = search.trim();
      if (next === appliedQ.current) return;
      appliedQ.current = next; setQ(next); setPage(0);
    }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  const params = { skip: page * PAGE_SIZE, limit: PAGE_SIZE, ...(q && { q }), ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v)) };
  const { data, isLoading, isError, isFetching, refetch } = useBorrowerList(params);
  const active = !!q || Object.values(filters).some(Boolean);
  const clear = () => { setSearch(""); setQ(""); appliedQ.current = ""; setFilters(NO_FILTERS); setPage(0); };
  const setFilter = (key, value) => { setFilters({ ...filters, [key]: value }); setPage(0); };
  const total = data?.total ?? 0;
  const from = total ? page * PAGE_SIZE + 1 : 0;
  const to = Math.min((page + 1) * PAGE_SIZE, total);

  return (
    <section data-testid={BORROWERS.page} className="space-y-8">
      <div className="max-w-2xl space-y-3">
        <h1 className="text-h2 text-ink">Borrowers</h1>
        <p className="text-body text-mute">Search borrowers and filter by loan status, DPD bucket, verification status{(data?.agents || []).length > 0 ? " and agent" : ""}. Source: simulated data.</p>
      </div>
      <BorrowerFilters search={search} onSearch={setSearch} filters={filters} onFilter={setFilter} agents={data?.agents || []} active={active} onClear={clear} />
      <div className="rounded-panel bg-surface p-4 sm:p-6" aria-busy={isFetching}>
        {isLoading && (
          <p data-testid={BORROWERS.loading} role="status" className="flex items-center gap-3 p-6 text-body text-mute"><Loader2 size={18} className="animate-spin" aria-hidden="true" /> Loading borrowers…</p>
        )}
        {isError && (
          <div data-testid={BORROWERS.error} role="alert" className="space-y-4 p-6">
            <p className="text-body text-ink">Borrowers could not be loaded. Check your connection and try again.</p>
            <PillButton data-testid={BORROWERS.retry} onClick={() => refetch()}>Try again</PillButton>
          </div>
        )}
        {data && !isError && total === 0 && (
          <div data-testid={BORROWERS.empty} className="space-y-4 p-6">
            <p className="text-body text-ink">{active ? "No borrowers match these filters." : "No borrowers are assigned to you yet."}</p>
            {active && <PillButton variant="secondary" data-testid={BORROWERS.emptyClear} onClick={clear}>Clear filters</PillButton>}
          </div>
        )}
        {data && !isError && total > 0 && (
          <>
            <DataTable testId="borrowers-table" columns={borrowerColumns} rows={data.items} rowKey={(r) => r.id} rowHref={(r) => `/borrowers/${r.id}`} rowTestId={(r) => BORROWERS.row(r.borrower_ref)} cardTestId={(r) => BORROWERS.card(r.borrower_ref)} />
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 px-2">
              <p data-testid={BORROWERS.pageInfo} role="status" className="text-small text-mute">Showing {from}–{to} of {total} borrowers</p>
              {total > PAGE_SIZE && (
                <div className="flex gap-2">
                  <PillButton variant="secondary" data-testid={BORROWERS.prev} disabled={page === 0} onClick={() => setPage(page - 1)}>Previous</PillButton>
                  <PillButton variant="secondary" data-testid={BORROWERS.next} disabled={to >= total} onClick={() => setPage(page + 1)}>Next</PillButton>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </section>
  );
}
