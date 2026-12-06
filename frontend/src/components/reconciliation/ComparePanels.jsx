import { Check, Minus, X } from "lucide-react";
import { EXC } from "@/constants/testIds";
import { formatDateTime, formatPaise } from "@/utils/format";

const show = (kind, value) => {
  if (value === null || value === undefined) return "No ledger entry";
  if (kind === "paise") return formatPaise(value);
  if (kind === "datetime") return formatDateTime(value);
  return String(value);
};

const STATE = {
  MATCH: { icon: Check, label: "Matches", cls: "text-ink" },
  DIFFERENT: { icon: X, label: "Differs", cls: "font-medium text-ink" },
  MISSING: { icon: Minus, label: "Missing", cls: "text-mute" },
};

const Row = ({ side, row }) => {
  const base = STATE[row.state];
  const { icon: Icon, cls } = base;
  const label = row.state === "MISSING" && side === "source" ? "Unmatched" : base.label;
  const value = side === "ledger" ? row.ledger_value : row.source_value;
  const differs = row.state === "DIFFERENT";
  return (
    <div data-testid={EXC.field(side, row.key)} className={`flex h-[72px] items-center justify-between gap-3 rounded-card border px-4 ${differs ? "border-ink bg-lime-soft" : "bg-white"}`}>
      <div className="min-w-0">
        <p className="text-label text-mute">{row.label}</p>
        <p className={`truncate text-small ${row.state === "MISSING" && side === "ledger" ? "text-mute" : "text-ink"}`}>{show(row.kind, value)}</p>
      </div>
      <span data-testid={`${EXC.fieldState(row.key)}-${side}`} className={`inline-flex shrink-0 items-center gap-1 text-label ${cls}`}><Icon size={14} aria-hidden="true" />{label}</span>
    </div>
  );
};

const Panel = ({ side, title, note, rows, testId }) => (
  <section data-testid={testId} aria-label={title} className="space-y-3 rounded-panel bg-surface p-5 sm:p-6">
    <div className="mb-1"><h3 className="text-h3 text-ink">{title}</h3><p className="text-label text-mute">{note}</p></div>
    {rows.map((r) => <Row key={r.key} side={side} row={r} />)}
  </section>
);

export const ComparePanels = ({ recon }) => (
  <div className="grid gap-6 lg:grid-cols-2">
    <Panel side="ledger" testId={EXC.panelLedger} title="Lender ledger" note={recon.ledger ? `${recon.ledger.ledger_ref} · simulated` : "No matching entry"} rows={recon.comparison} />
    <Panel side="source" testId={EXC.panelSource} title="Payment source" note={`${recon.txn.source?.name || "Unknown source"} · simulated`} rows={recon.comparison} />
  </div>
);
