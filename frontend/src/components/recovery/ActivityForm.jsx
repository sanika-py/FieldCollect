import { useState } from "react";
import { PillButton } from "@/components/common/PillButton";
import { CASE } from "@/constants/testIds";
import { errorMessage } from "@/hooks/useExceptions";
import { useCaseAction } from "@/hooks/useRecovery";

const FIELD = "w-full rounded-card border bg-white p-3 text-small text-ink";
const TYPES = [["CALL", "Call"], ["VISIT", "Visit"], ["NOTE", "Note"], ["PROMISE_TO_PAY", "Promise to pay"]];

export const ActivityForm = ({ caseId }) => {
  const act = useCaseAction(caseId);
  const [type, setType] = useState("NOTE");
  const [outcome, setOutcome] = useState("");
  const [note, setNote] = useState("");
  const [amount, setAmount] = useState("");
  const [date, setDate] = useState("");
  const [problem, setProblem] = useState("");
  const submit = (e) => {
    e.preventDefault();
    if (type === "PROMISE_TO_PAY" && (!/^\d+(\.\d{1,2})?$/.test(amount.trim()) || !date)) return setProblem("Enter the promised amount in rupees and the promised date.");
    if (type === "NOTE" && !note.trim()) return setProblem("Write the note.");
    setProblem("");
    const body = { type, outcome: outcome.trim(), note: note.trim(), ...(type === "PROMISE_TO_PAY" && { promised_amount: amount.trim(), promised_date: date }) };
    act.mutate({ path: "activities", body }, { onSuccess: () => { setOutcome(""); setNote(""); setAmount(""); setDate(""); } });
  };
  const shown = problem || (act.isError ? errorMessage(act.error, "The activity could not be saved.") : "");
  return (
    <form onSubmit={submit} noValidate className="space-y-4 rounded-card border bg-white p-5">
      <h3 className="text-h3 text-ink">Log what happened</h3>
      <label className="flex flex-col gap-1 text-label text-mute">Type
        <select data-testid={CASE.activityType} value={type} onChange={(e) => setType(e.target.value)} className="h-control rounded-pill border bg-white px-5 text-small text-ink">{TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
      </label>
      {type === "PROMISE_TO_PAY" && (
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="flex flex-col gap-1 text-label text-mute">Promised amount (₹)<input data-testid={CASE.activityAmount} value={amount} onChange={(e) => setAmount(e.target.value)} inputMode="decimal" className={FIELD} placeholder="5000.00" /></label>
          <label className="flex flex-col gap-1 text-label text-mute">Promised date<input data-testid={CASE.activityDate} type="date" value={date} onChange={(e) => setDate(e.target.value)} className={FIELD} /></label>
        </div>
      )}
      {(type === "CALL" || type === "VISIT") && <label className="flex flex-col gap-1 text-label text-mute">Outcome<input data-testid={CASE.activityOutcome} value={outcome} onChange={(e) => setOutcome(e.target.value)} maxLength={200} className={FIELD} placeholder="e.g. Spoke to borrower" /></label>}
      <label className="flex flex-col gap-1 text-label text-mute">Note<textarea data-testid={CASE.activityNote} value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={2000} className={FIELD} /></label>
      {act.isSuccess && !shown && <p data-testid={CASE.activitySaved} role="status" className="text-small text-ink">Saved to the case.</p>}
      {shown && <p data-testid={CASE.activityError} role="alert" className="text-small text-ink">{shown}</p>}
      <PillButton data-testid={CASE.activitySubmit} type="submit" disabled={act.isPending}>{act.isPending ? "Saving…" : "Save activity"}</PillButton>
    </form>
  );
};
