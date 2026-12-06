import { useState } from "react";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { PillButton } from "@/components/common/PillButton";
import { EXC } from "@/constants/testIds";
import { errorMessage, useResolve } from "@/hooks/useExceptions";

const FIELD = "w-full rounded-card border bg-white p-4 text-small text-ink";

export const ResolveForm = ({ exception }) => {
  const resolve = useResolve(exception.id);
  const [note, setNote] = useState("");
  const [evidence, setEvidence] = useState("");
  const [problem, setProblem] = useState("");
  const [confirming, setConfirming] = useState(false);
  const send = () => resolve.mutate({ resolution_note: note.trim(), evidence_refs: evidence.split("\n").map((r) => r.trim()).filter(Boolean) }, { onSettled: () => setConfirming(false) });
  const submit = (e) => {
    e.preventDefault();
    const refs = evidence.split("\n").map((r) => r.trim()).filter(Boolean);
    if (note.trim().length < 5) return setProblem("Write a resolution note of at least 5 characters.");
    if (refs.length === 0) return setProblem("Add at least one evidence reference, one per line.");
    setProblem("");
    setConfirming(true);
  };
  const shown = problem || (resolve.isError ? errorMessage(resolve.error, "The exception could not be resolved.") : "");
  return (
    <form data-testid={EXC.resolveForm} onSubmit={submit} noValidate className="space-y-4 rounded-card border bg-white p-5">
      <h3 className="text-h3 text-ink">Resolve</h3>
      <label className="flex flex-col gap-1 text-label text-mute">
        Resolution note (required)
        <textarea data-testid={EXC.resolveNote} value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={2000} className={FIELD} placeholder="What was checked and what the outcome is" />
      </label>
      <label className="flex flex-col gap-1 text-label text-mute">
        Evidence references (required, one per line)
        <textarea data-testid={EXC.resolveEvidence} value={evidence} onChange={(e) => setEvidence(e.target.value)} rows={3} className={FIELD} placeholder="e.g. LED-345001 or bank statement 04 Dec, page 2" />
      </label>
      {shown && <p data-testid={EXC.resolveError} role="alert" className="text-small text-ink">{shown}</p>}
      <PillButton data-testid={EXC.resolveSubmit} type="submit" disabled={resolve.isPending}>{resolve.isPending ? "Resolving…" : "Review and resolve"}</PillButton>
      <ConfirmDialog open={confirming} pending={resolve.isPending} title="Resolve this exception?" description="The note and evidence are recorded in the audit trail and the exception is closed." confirmLabel="Yes, resolve" onConfirm={send} onCancel={() => setConfirming(false)} />
    </form>
  );
};
