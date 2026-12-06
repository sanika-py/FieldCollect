import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Loader2 } from "lucide-react";
import { PillButton } from "@/components/common/PillButton";
import { StatusChip } from "@/components/common/StatusChip";
import { AssignForm } from "@/components/reconciliation/AssignForm";
import { ComparePanels } from "@/components/reconciliation/ComparePanels";
import { diffText } from "@/components/reconciliation/ExceptionsTable";
import { ResolveForm } from "@/components/reconciliation/ResolveForm";
import { EXC } from "@/constants/testIds";
import { useException } from "@/hooks/useExceptions";
import { formatDateTime, formatPaise } from "@/utils/format";

const Fact = ({ label, testId, children }) => (
  <div data-testid={testId} className="rounded-card border bg-white p-5"><p className="text-label text-mute">{label}</p><div className="mt-1 text-small text-ink">{children}</div></div>
);

const Resolution = ({ e }) => (
  <div data-testid={EXC.resolution} className="space-y-2 rounded-card border bg-white p-5">
    <h3 className="text-h3 text-ink">Resolved</h3>
    <p className="text-small text-ink">{e.resolution_note}</p>
    <p className="text-label text-mute">Evidence: {e.evidence_refs.join(" · ")}</p>
    <p className="text-label text-mute">By {e.resolved_by?.full_name} on {formatDateTime(e.resolved_at)}</p>
  </div>
);

export default function ExceptionDetail() {
  const { exceptionId } = useParams();
  const { data: e, isLoading, isError, error, refetch } = useException(exceptionId);
  const recon = e?.reconciliation;
  const bal = recon?.balance;

  return (
    <section data-testid={EXC.detail} className="space-y-8">
      <Link data-testid={EXC.back} to="/reconciliation" className="inline-flex items-center gap-2 text-small font-medium text-ink underline"><ArrowLeft size={16} aria-hidden="true" /> All exceptions</Link>
      {isLoading && <p role="status" className="flex items-center gap-3 text-body text-mute"><Loader2 size={18} className="animate-spin" aria-hidden="true" /> Loading exception…</p>}
      {isError && (
        <div data-testid={EXC.notFound} role="alert" className="space-y-4">
          <p className="text-body text-ink">{error?.response?.status === 404 ? "This exception does not exist or is not in your organisation." : "The exception could not be loaded."}</p>
          {error?.response?.status !== 404 && <PillButton onClick={() => refetch()}>Try again</PillButton>}
        </div>
      )}
      {e && (
        <>
          <div className="max-w-3xl space-y-3">
            <div className="flex flex-wrap items-center gap-3">
              <span data-testid={EXC.type}><StatusChip status={e.exception_type} /></span>
              <span data-testid={EXC.status}><StatusChip status={`EX_${e.status}`} /></span>
              <span className="text-label text-mute">{e.borrower?.full_name} · {e.borrower?.borrower_ref} · {e.loan_ref} · opened {formatDateTime(e.opened_at)}</span>
            </div>
            <div className="rounded-card border border-ink bg-lime-soft p-4"><p className="text-label text-mute">What needs attention</p><p data-testid={EXC.summaryText} className="text-body text-ink">{e.summary}</p></div>
          </div>
          {recon && <ComparePanels recon={recon} />}
          <div className="grid gap-4 md:grid-cols-3">
            <Fact label="Difference (source minus ledger)" testId={EXC.diff}>{diffText(e.diff_paise)}{e.diff_paise > 0 && <span className="block text-label text-mute">Source reports more than the ledger</span>}{e.diff_paise < 0 && <span className="block text-label text-mute">Ledger holds more than the source</span>}</Fact>
            <Fact label="How the ledger entry was found" testId={EXC.match}>{recon?.match_confidence} · {recon?.match_type === "UTR" ? "same UTR" : recon?.match_type === "DATE_AMOUNT" ? "date and amount" : "no match"}<span className="block text-label text-mute">{recon?.notes}</span></Fact>
            {bal && <Fact label="Balances" testId={EXC.balance}>Source-reported {formatPaise(bal.source_reported_paise)}<br />Lender-confirmed {formatPaise(bal.lender_confirmed_paise)}<span className="block text-label text-mute">{recon.balance_state === "PROVISIONAL" ? "Provisional: the lender's allocation or balance is not confirmed" : "Confirmed"}</span></Fact>}
          </div>
          {e.status === "RESOLVED" ? <Resolution e={e} /> : (
            <div className="grid gap-6 lg:grid-cols-2"><AssignForm key={e.assigned_to?.id || "none"} exception={e} /><ResolveForm exception={e} /></div>
          )}
          <div data-testid={EXC.history} className="space-y-2">
            <h3 className="text-h3 text-ink">History</h3>
            <ul className="space-y-1 text-small text-mute">{e.history.map((h, i) => <li key={i}>{formatDateTime(h.at)} · {h.event_type.replace("EXCEPTION_", "").toLowerCase()}</li>)}</ul>
          </div>
        </>
      )}
    </section>
  );
}
