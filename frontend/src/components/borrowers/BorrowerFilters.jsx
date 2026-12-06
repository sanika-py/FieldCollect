import { Search } from "lucide-react";
import { BORROWERS } from "@/constants/testIds";
import { PillButton } from "@/components/common/PillButton";
import { STATUS_MAP } from "@/components/common/StatusChip";

const PILL = "h-10 rounded-pill border bg-white px-4 text-small text-ink focus-visible:outline-none";
const VERIFICATION = ["VERIFIED", "PENDING_CONFIRMATION", "MISMATCH", "DUPLICATE", "FAILED", "STALE_DATA", "MANUAL_REVIEW", "UNVERIFIED"];
const BUCKETS = ["Current", "1-30", "31-60", "61-90", "90+"];

const Select = ({ label, testId, value, onChange, children }) => (
  <label className="flex flex-col gap-1 text-label text-mute">
    {label}
    <select data-testid={testId} value={value} onChange={(e) => onChange(e.target.value)} className={PILL}>{children}</select>
  </label>
);

export const BorrowerFilters = ({ search, onSearch, filters, onFilter, agents, active, onClear }) => (
  <div className="space-y-4">
    <label className="relative block max-w-xl">
      <span className="sr-only">Search borrowers</span>
      <Search size={18} aria-hidden="true" className="absolute left-4 top-1/2 -translate-y-1/2 text-mute" />
      <input data-testid={BORROWERS.search} type="search" value={search} onChange={(e) => onSearch(e.target.value)} placeholder="Search name, borrower ID or loan ID"
        className="h-control w-full rounded-pill border bg-white pl-11 pr-4 text-body text-ink placeholder:text-mute" />
    </label>
    <div className="flex flex-wrap items-end gap-3">
      <Select label="Loan status" testId={BORROWERS.filterStatus} value={filters.status} onChange={(v) => onFilter("status", v)}>
        <option value="">All</option><option value="ACTIVE">Active</option><option value="CLOSED">Closed</option>
      </Select>
      <Select label="DPD bucket" testId={BORROWERS.filterDpd} value={filters.dpd_bucket} onChange={(v) => onFilter("dpd_bucket", v)}>
        <option value="">All</option>{BUCKETS.map((b) => <option key={b} value={b}>{b}{b === "Current" ? "" : " days"}</option>)}
      </Select>
      <Select label="Verification" testId={BORROWERS.filterVerification} value={filters.verification} onChange={(v) => onFilter("verification", v)}>
        <option value="">All</option>{VERIFICATION.map((v) => <option key={v} value={v}>{STATUS_MAP[v].label}</option>)}
      </Select>
      {agents.length > 0 && (
        <Select label="Agent" testId={BORROWERS.filterAgent} value={filters.agent} onChange={(v) => onFilter("agent", v)}>
          <option value="">All</option><option value="unassigned">Unassigned</option>
          {agents.map((a) => <option key={a.id} value={a.id}>{a.full_name}</option>)}
        </Select>
      )}
      {active && <PillButton variant="secondary" className="h-10 min-h-10" data-testid={BORROWERS.clear} onClick={onClear}>Clear filters</PillButton>}
    </div>
  </div>
);
