import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Info, LayoutDashboard, Loader2, ShieldCheck, Users } from "lucide-react";
import { ROLE_SELECT } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { homePathFor } from "@/utils/navigation";

const ROLES = [
  { role: "ADMIN", icon: ShieldCheck, title: "Admin", text: "Access platform administration, user management, organization oversight, and system activity." },
  { role: "MANAGER", icon: LayoutDashboard, title: "Manager", text: "Review borrowers, monitor payment verification, investigate discrepancies, and manage recovery operations." },
  { role: "AGENT", icon: Users, title: "Agent", text: "View assigned borrower accounts, review relevant payment information, and manage permitted recovery activities." },
];

const RoleCard = ({ role, icon: Icon, title, text, busy, disabled, onSelect }) => (
  <button
    type="button"
    onClick={() => onSelect(role)}
    disabled={disabled}
    data-testid={ROLE_SELECT.card(role)}
    aria-label={`Continue as ${title}`}
    className="group flex h-full flex-col rounded-panel border bg-white p-7 text-left shadow-card transition-[transform,border-color,box-shadow] duration-200 hover:-translate-y-1 hover:border-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ink disabled:cursor-wait disabled:opacity-70 sm:p-8"
  >
    <span className="flex h-14 w-14 items-center justify-center rounded-full bg-lime text-ink" aria-hidden="true"><Icon size={24} strokeWidth={1.8} /></span>
    <span className="mt-8 text-h3 text-ink">{title}</span>
    <span className="mt-2 flex-1 text-small leading-relaxed text-mute">{text}</span>
    <span data-testid={ROLE_SELECT.button(role)} className="mt-8 inline-flex h-12 items-center justify-center gap-2 rounded-pill bg-ink px-6 text-small font-medium text-white transition-colors group-hover:bg-lime group-hover:text-ink">
      {busy ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : null}
      Continue as {title} {!busy && <ArrowRight size={16} aria-hidden="true" />}
    </span>
  </button>
);

export const RoleSelect = () => {
  const { enterDemo } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState("");

  const select = async (role) => {
    setBusy(role);
    setError("");
    try {
      const user = await enterDemo(role);
      navigate(homePathFor(user.role), { replace: true });
    } catch (err) {
      setError(err.response?.data?.error?.message || "Cannot reach the server. Please try again.");
      setBusy(null);
    }
  };

  return (
    <section data-testid={ROLE_SELECT.root} className="mx-auto max-w-container py-6 sm:py-12">
      <div className="mx-auto max-w-2xl text-center">
        <h1 data-testid={ROLE_SELECT.title} className="text-display text-ink">Welcome to FieldCollect</h1>
        <p className="mt-5 text-body text-mute">Choose your workspace to explore the FieldCollect platform.</p>
      </div>
      <div className="mt-12 grid gap-5 md:grid-cols-3">
        {ROLES.map((r) => <RoleCard key={r.role} {...r} busy={busy === r.role} disabled={!!busy} onSelect={select} />)}
      </div>
      {error && <p role="alert" data-testid={ROLE_SELECT.error} className="mx-auto mt-6 max-w-3xl rounded-control border border-red-200 bg-red-50 px-4 py-3 text-small text-red-700">{error}</p>}
      <div data-testid={ROLE_SELECT.note} className="mx-auto mt-8 flex max-w-4xl gap-3 rounded-card bg-lime-soft px-5 py-4 text-small leading-relaxed text-ink">
        <Info size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
        <p><span className="font-medium">Demonstration Access:</span> For this hackathon presentation, the sign-in and credential authentication process has been temporarily skipped to allow evaluators to explore the platform directly through the available roles. In a production environment, user accounts and login credentials would be created and provided by the administrator.</p>
      </div>
    </section>
  );
};
