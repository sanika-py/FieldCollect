import { useState } from "react";
import { Link } from "react-router-dom";
import { PillButton } from "@/components/common/PillButton";
import { StatusChip } from "@/components/common/StatusChip";
import { REC } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { errorMessage } from "@/hooks/useExceptions";
import { useAssignableAgents, useOpenCase } from "@/hooks/useRecovery";
import { formatDateTime, formatPaise } from "@/utils/format";
import { DecisionForm } from "./DecisionForm";
import { APPROVAL, reasonText } from "./labels";

const OVERRIDABLE = ["INVESTIGATE", "REVIEW", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE"];

export const RecommendationCard = ({ rec, compact = false, inCase = false }) => {
  const { user } = useAuth();
  const manager = user?.role === "MANAGER" || user?.role === "ADMIN";
  const [form, setForm] = useState(null);
  const openCase = useOpenCase();
  const needsCase = manager && !rec.case_id;
  const agents = useAssignableAgents(needsCase);
  const [agentId, setAgentId] = useState("");
  const pending = rec.approval_state === "PENDING";
  const canOverride = rec.approval_state !== "OVERRIDDEN" && OVERRIDABLE.includes(rec.action) && !rec.decision;
  return (
    <article data-testid={REC.card(rec.id)} className="space-y-5 rounded-card border bg-white p-5 sm:p-6">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-h3 text-ink">{rec.borrower_name}</h2>
          <p className="text-label text-mute">{rec.borrower_ref} · {rec.loan_ref} · {rec.dpd} days past due · overdue {formatPaise(rec.overdue_paise || 0)}</p>
        </div>
        <div className="sm:text-right">
          <span data-testid={REC.action(rec.id)}><StatusChip status={rec.effective_action} /></span>
          <p className="mt-1 text-label text-mute">{rec.label}{rec.approval_state === "OVERRIDDEN" && ` (rule said ${rec.action.toLowerCase().replace(/_/g, " ")})`}</p>
        </div>
      </header>
      <ul data-testid={REC.reasons(rec.id)} className="space-y-1 text-small text-ink">{rec.reason_codes.map((c) => <li key={c}>{reasonText(c)}</li>)}</ul>
      {rec.priority_score !== null && <p data-testid={REC.priority(rec.id)} className="text-small text-ink">Priority score {rec.priority_score}. It only orders accounts that are eligible.</p>}
      <p data-testid={REC.approval(rec.id)} className="text-small text-ink"><span className="text-mute">Approval: </span>{APPROVAL[rec.approval_state]}{rec.decision?.reason ? ` — “${rec.decision.reason}”` : ""}</p>
      {!compact && (
        <dl className="grid gap-3 text-small sm:grid-cols-2">
          <div><dt className="text-label text-mute">Data fresh as of</dt><dd data-testid={REC.freshness(rec.id)}>{formatDateTime(rec.data_fresh_as_of)} · rules {rec.rule_version}</dd></div>
          <div><dt className="text-label text-mute">Would change if</dt><dd>{rec.change_conditions.join("; ")}</dd></div>
          <div className="sm:col-span-2"><dt className="text-label text-mute">Evidence considered ({rec.evidence_refs.length} records)</dt>
            <dd data-testid={REC.evidence(rec.id)}>{rec.source_records.length ? rec.source_records.map((s) => `${s.txn_ref} (${s.source_code}: ${(s.verification || "not verified").toLowerCase().replace(/_/g, " ")}, ledger ${(s.reconciliation || "not run").toLowerCase().replace(/_/g, " ")})`).join(" · ") : "No payments on this loan"}
              {rec.unresolved.length > 0 && <span className="block text-mute">Open: {rec.unresolved.join(", ")}</span>}</dd></div>
        </dl>
      )}
      <div className="flex flex-wrap gap-3">
        {rec.case_id ? (!inCase && <PillButton as={Link} to={`/cases/${rec.case_id}`} variant="secondary">Open case</PillButton>)
          : needsCase && (
            <>
              <select data-testid={REC.caseAgent(rec.id)} aria-label="Agent for the new case" value={agentId} onChange={(e) => setAgentId(e.target.value)} className="h-control rounded-pill border bg-white px-5 text-small text-ink">
                <option value="">Assign an agent…</option>{(agents.data || []).map((a) => <option key={a.id} value={a.id}>{a.full_name}</option>)}
              </select>
              <PillButton data-testid={REC.openCase(rec.id)} variant="secondary" disabled={openCase.isPending || !agentId} onClick={() => openCase.mutate({ loan_id: rec.loan_id, agent_id: agentId })}>Create case</PillButton>
            </>
          )}
        {manager && pending && <PillButton data-testid={REC.approve(rec.id)} onClick={() => setForm("approve")}>{rec.action === "HOLD" ? "Release hold" : "Approve"}</PillButton>}
        {manager && pending && <PillButton data-testid={REC.reject(rec.id)} variant="secondary" onClick={() => setForm("reject")}>Reject</PillButton>}
        {manager && canOverride && <PillButton data-testid={REC.override(rec.id)} variant="secondary" onClick={() => setForm("override")}>Override with reason</PillButton>}
      </div>
      {openCase.isError && <p data-testid={REC.caseError(rec.id)} role="alert" className="text-small text-ink">{errorMessage(openCase.error, "The case could not be created.")}</p>}
      {form && <DecisionForm rec={rec} kind={form} onDone={() => setForm(null)} />}
    </article>
  );
};
