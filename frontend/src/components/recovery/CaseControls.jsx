import { useState } from "react";
import { PillButton } from "@/components/common/PillButton";
import { CASE } from "@/constants/testIds";
import { errorMessage } from "@/hooks/useExceptions";
import { useAssignableAgents, useCaseAction } from "@/hooks/useRecovery";

const FIELD = "h-control rounded-pill border bg-white px-5 text-small text-ink";

export const CaseControls = ({ c, manager }) => {
  const act = useCaseAction(c.id);
  const agents = useAssignableAgents(manager);
  const [follow, setFollow] = useState("");
  const [reason, setReason] = useState("");
  const [agent, setAgent] = useState(c.agent_id);
  const [problem, setProblem] = useState("");
  const send = (path, body) => { setProblem(""); act.mutate({ path, body }); };
  const shown = problem || (act.isError ? errorMessage(act.error, "That action could not be completed.") : "");
  return (
    <div className="space-y-5 rounded-card border bg-white p-5">
      <h3 className="text-h3 text-ink">Case actions</h3>
      <div className="flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1 text-label text-mute">Next follow-up<input data-testid={CASE.followUp} type="datetime-local" value={follow} onChange={(e) => setFollow(e.target.value)} className={FIELD} /></label>
        <PillButton data-testid={CASE.followUpSave} variant="secondary" disabled={!follow || act.isPending} onClick={() => send("follow-up", { next_follow_up_at: new Date(`${follow}:00+05:30`).toISOString() })}>Set follow-up</PillButton>
      </div>
      {manager && (
        <div className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1 text-label text-mute">Assigned agent
            <select data-testid={CASE.assign} value={agent} onChange={(e) => setAgent(e.target.value)} className={FIELD}>{(agents.data || []).map((a) => <option key={a.id} value={a.id}>{a.full_name}</option>)}</select>
          </label>
          <PillButton data-testid={CASE.assignSave} variant="secondary" disabled={agent === c.agent_id || act.isPending} onClick={() => send("assign", { agent_id: agent })}>Assign</PillButton>
          {c.status !== "OPEN" && <PillButton data-testid={CASE.reopen} variant="secondary" onClick={() => send("status", { status: "OPEN" })}>Reopen case</PillButton>}
          {c.status !== "CLOSED" && <PillButton data-testid={CASE.close} variant="secondary" onClick={() => send("status", { status: "CLOSED" })}>Close case</PillButton>}
        </div>
      )}
      {c.status === "OPEN" && (
        <div className="flex flex-wrap items-end gap-3">
          <label className="flex min-w-0 flex-1 flex-col gap-1 text-label text-mute">Escalate to a manager<input data-testid={CASE.escalateReason} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={1000} className="h-control rounded-pill border bg-white px-5 text-small text-ink" placeholder="Why this needs a manager" /></label>
          <PillButton data-testid={CASE.escalate} variant="secondary" disabled={act.isPending} onClick={() => (reason.trim().length < 10 ? setProblem("Write a reason of at least 10 characters.") : send("escalate", { reason: reason.trim() }))}>Escalate</PillButton>
        </div>
      )}
      {act.isSuccess && !shown && <p data-testid={CASE.actionSaved} role="status" className="text-small text-ink">Case updated.</p>}
      {shown && <p data-testid={CASE.actionError} role="alert" className="text-small text-ink">{shown}</p>}
    </div>
  );
};
