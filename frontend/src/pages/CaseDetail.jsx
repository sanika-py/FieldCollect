import { Link, useParams } from "react-router-dom";
import { CheckSquare, ChevronLeft } from "lucide-react";
import { ActivityForm } from "@/components/recovery/ActivityForm";
import { CaseControls } from "@/components/recovery/CaseControls";
import { RecommendationCard } from "@/components/recovery/RecommendationCard";
import { CASE } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { useCase } from "@/hooks/useRecovery";
import { formatDateTime, formatPaise } from "@/utils/format";

const TYPE = { CALL: "Call", VISIT: "Visit", NOTE: "Note", PROMISE_TO_PAY: "Promise to pay", ESCALATION_REQUEST: "Escalation" };

export default function CaseDetail() {
  const { caseId } = useParams();
  const { user } = useAuth();
  const { data: c, isLoading, isError } = useCase(caseId);
  if (isLoading) return <p className="text-small text-mute">Loading case…</p>;
  if (isError || !c) return <p role="alert" className="text-small text-ink">This case could not be found.</p>;
  const manager = user?.role === "MANAGER" || user?.role === "ADMIN";
  return (
    <section data-testid={CASE.detail} className="space-y-8">
      <Link to="/cases" className="inline-flex items-center gap-1 text-small text-ink underline"><ChevronLeft size={16} aria-hidden="true" />All cases</Link>
      <div className="space-y-2">
        <h1 className="text-h2 text-ink">{c.borrower_name}</h1>
        <p data-testid={CASE.status} className="text-body text-mute">{c.borrower_ref} · {c.loan_ref} · status {c.status.toLowerCase()} · priority {c.priority.toLowerCase()} · follow-up {formatDateTime(c.next_follow_up_at)}</p>
      </div>
      {c.recommendation ? <RecommendationCard rec={c.recommendation} inCase /> : <p className="text-small text-mute">No recommendation yet for this account.</p>}
      <div data-testid={CASE.checklist} className="space-y-3 rounded-card border bg-surface p-5">
        <h3 className="text-h3 text-ink">Before you contact the borrower</h3>
        <ul className="space-y-2">{c.checklist.map((i) => <li key={i.key} className="flex items-start gap-2 text-small text-ink"><CheckSquare size={16} className="mt-0.5 shrink-0" aria-hidden="true" />{i.label}</li>)}</ul>
        <p data-testid={CASE.noMessages} className="text-label text-mute">This system never sends messages to borrowers.</p>
      </div>
      <div className="grid gap-6 lg:grid-cols-2"><ActivityForm caseId={c.id} /><CaseControls key={c.agent_id + c.status} c={c} manager={manager} /></div>
      <div className="space-y-3">
        <h3 className="text-h3 text-ink">Activity</h3>
        {c.activities.length === 0 && <p className="text-small text-mute">Nothing logged yet.</p>}
        <ul data-testid={CASE.activityList} className="space-y-3">
          {c.activities.map((a) => (
            <li key={a.id} data-testid={CASE.activity(a.id)} className="rounded-card border bg-white p-4 text-small text-ink">
              <span className="font-medium">{TYPE[a.type]}</span> <span className="text-mute">· {formatDateTime(a.at)}</span>
              {a.promised_amount_paise !== null && <span className="block">Promised {formatPaise(a.promised_amount_paise)} by {a.promised_date}</span>}
              {a.outcome && <span className="block">Outcome: {a.outcome}</span>}
              {a.note && <span className="block text-mute">{a.note}</span>}
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
