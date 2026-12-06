import { useState } from "react";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { PillButton } from "@/components/common/PillButton";
import { REC } from "@/constants/testIds";
import { errorMessage } from "@/hooks/useExceptions";
import { useDecide } from "@/hooks/useRecovery";

const FIELD = "w-full rounded-card border bg-white p-3 text-small text-ink";
const ACTIONS = ["WAIT", "HOLD", "REVIEW", "INVESTIGATE", "REFRESH_DATA", "INSUFFICIENT_EVIDENCE"];

export const DecisionForm = ({ rec, kind, onDone }) => {
  const decide = useDecide(rec.id);
  const [reason, setReason] = useState("");
  const [action, setAction] = useState(ACTIONS.find((a) => a !== rec.action));
  const [problem, setProblem] = useState("");
  const [confirming, setConfirming] = useState(false);
  const send = () => decide.mutate(kind === "approve" ? { kind, note: reason.trim() } : kind === "reject" ? { kind, reason: reason.trim() } : { kind, reason: reason.trim(), action }, { onSuccess: onDone, onSettled: () => setConfirming(false) });
  const submit = (e) => {
    e.preventDefault();
    if (kind !== "approve" && reason.trim().length < 10) return setProblem("Write a reason of at least 10 characters.");
    setProblem("");
    setConfirming(true);
  };
  const shown = problem || (decide.isError ? errorMessage(decide.error, "The decision could not be saved.") : "");
  return (
    <form data-testid={REC.decisionForm} onSubmit={submit} noValidate className="space-y-3 rounded-card border bg-surface p-4">
      {kind === "override" && (
        <label className="flex flex-col gap-1 text-label text-mute">Replace the outcome with
          <select data-testid={REC.decisionAction} value={action} onChange={(e) => setAction(e.target.value)} className="h-control rounded-pill border bg-white px-5 text-small text-ink">
            {ACTIONS.filter((a) => a !== rec.action).map((a) => <option key={a} value={a}>{a.replace(/_/g, " ").toLowerCase()}</option>)}
          </select>
        </label>
      )}
      <label className="flex flex-col gap-1 text-label text-mute">{kind === "approve" ? "Approval note (optional)" : "Written reason (required)"}
        <textarea data-testid={REC.decisionReason} value={reason} onChange={(e) => setReason(e.target.value)} rows={2} maxLength={1000} className={FIELD} />
      </label>
      {shown && <p data-testid={REC.decisionError} role="alert" className="text-small text-ink">{shown}</p>}
      <PillButton data-testid={REC.decisionSubmit} type="submit" disabled={decide.isPending}>{decide.isPending ? "Saving…" : `Review ${kind}`}</PillButton>
      <ConfirmDialog open={confirming} pending={decide.isPending} title={`${kind === "approve" ? (rec.action === "HOLD" ? "Release this hold?" : "Approve this recommendation?") : kind === "reject" ? "Reject this recommendation?" : "Override this recommendation?"}`}
        description={`${rec.borrower_name} (${rec.borrower_ref}). This decision is recorded in the audit trail and cannot be changed afterwards.`} confirmLabel={kind === "approve" && rec.action === "HOLD" ? "Yes, release hold" : `Yes, ${kind}`} onConfirm={send} onCancel={() => setConfirming(false)} />
    </form>
  );
};
