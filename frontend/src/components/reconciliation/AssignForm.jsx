import { useState } from "react";
import { PillButton } from "@/components/common/PillButton";
import { EXC } from "@/constants/testIds";
import { errorMessage, useAssign, useAssignees } from "@/hooks/useExceptions";

export const AssignForm = ({ exception }) => {
  const assignees = useAssignees();
  const assign = useAssign(exception.id);
  const [choice, setChoice] = useState("");
  const value = choice || exception.assigned_to?.id || "";
  return (
    <form data-testid={EXC.assignForm} onSubmit={(e) => { e.preventDefault(); if (value) assign.mutate(value); }} className="space-y-4 rounded-card border bg-white p-5">
      <h3 className="text-h3 text-ink">Assign</h3>
      <label className="flex flex-col gap-1 text-label text-mute">
        Assign to
        <select data-testid={EXC.assignSelect} value={value} onChange={(e) => setChoice(e.target.value)} className="h-control rounded-pill border bg-white px-5 text-small text-ink">
          <option value="">Choose a person</option>
          {(assignees.data || []).map((u) => <option key={u.id} value={u.id}>{u.full_name} · {u.role.toLowerCase()}</option>)}
        </select>
      </label>
      {assign.isError && <p data-testid={EXC.assignError} role="alert" className="text-small text-ink">{errorMessage(assign.error, "The exception could not be assigned.")}</p>}
      <PillButton data-testid={EXC.assignSubmit} type="submit" variant="secondary" disabled={!value || assign.isPending}>{assign.isPending ? "Assigning…" : exception.status === "ASSIGNED" ? "Reassign" : "Assign"}</PillButton>
    </form>
  );
};
