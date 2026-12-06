import { PillButton } from "@/components/common/PillButton";
import { STATUS_MAP, StatusChip } from "@/components/common/StatusChip";
import { DESIGN_CHECK } from "@/constants/testIds";

export default function DesignCheck() {
  return (
    <section data-testid={DESIGN_CHECK.root} className="space-y-12">
      <div className="max-w-2xl space-y-3">
        <h1 className="text-h2 text-ink">Design check</h1>
        <p className="text-body text-mute">QA page for tokens, buttons and status chips. Not part of the product navigation.</p>
      </div>
      <div className="space-y-4 rounded-panel bg-surface p-6 sm:p-8">
        <h2 className="text-h3">Pill buttons (48 px)</h2>
        <div className="flex flex-wrap gap-3">
          <PillButton data-testid={DESIGN_CHECK.button("primary")}>Primary</PillButton>
          <PillButton variant="secondary" data-testid={DESIGN_CHECK.button("secondary")}>Secondary</PillButton>
          <span className="on-ink inline-flex rounded-pill bg-ink p-2">
            <PillButton variant="outline" data-testid={DESIGN_CHECK.button("outline")}>Outline on ink</PillButton>
          </span>
          <PillButton disabled>Disabled</PillButton>
        </div>
      </div>
      <div className="space-y-4 rounded-panel border bg-white p-6 sm:p-8">
        <h2 className="text-h3">Status chips</h2>
        <div className="flex flex-wrap gap-3">
          {Object.keys(STATUS_MAP).map((status) => (
            <span key={status} data-testid={DESIGN_CHECK.chip(status)}>
              <StatusChip status={status} />
            </span>
          ))}
        </div>
      </div>
      <div className="space-y-4 rounded-panel bg-surface p-6 sm:p-8">
        <h2 className="text-h3">Cards and shadows</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-card border bg-white p-6 text-small">Card, border only</div>
          <div className="rounded-card bg-white p-6 text-small shadow-card">Card, shadow-card</div>
          <div className="rounded-card bg-white p-6 text-small shadow-float">Floating, shadow-float</div>
        </div>
      </div>
    </section>
  );
}
