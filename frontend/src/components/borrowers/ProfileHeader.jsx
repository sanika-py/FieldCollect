import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { PROFILE } from "@/constants/testIds";

export const ProfileHeader = ({ profile }) => (
  <div className="space-y-4">
    <Link to="/borrowers" data-testid={PROFILE.back} className="inline-flex items-center gap-2 text-small text-mute hover:text-ink"><ArrowLeft size={16} aria-hidden="true" /> All borrowers</Link>
    <div className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 data-testid={PROFILE.name} className="text-h2 text-ink">{profile.full_name}</h1>
        <p className="mt-1 text-body text-mute">{profile.borrower_ref} · Agent: {profile.agent?.full_name || "Unassigned"}</p>
      </div>
      <span data-testid={PROFILE.source} className="inline-flex h-8 items-center rounded-pill bg-surface-soft px-4 text-label font-medium text-ink">Source: simulated · synthetic borrower</span>
    </div>
    <dl className="grid gap-3 rounded-card border bg-white p-5 text-small sm:grid-cols-3">
      {[["Phone", profile.phone_masked], ["PAN", profile.pan_masked], ["Aadhaar", profile.aadhaar_masked]].map(([label, value]) => (
        <div key={label}><dt className="text-label text-mute">{label} (masked)</dt><dd className="mt-1 text-ink">{value}</dd></div>
      ))}
    </dl>
  </div>
);
