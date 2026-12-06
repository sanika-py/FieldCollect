import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { Check, Loader2, Repeat } from "lucide-react";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { PillButton } from "@/components/common/PillButton";
import { SHELL } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { useDemoAccess } from "@/hooks/useDemoAccess";
import { homePathFor } from "@/utils/navigation";

const ROLES = [["ADMIN", "Admin"], ["MANAGER", "Manager"], ["AGENT", "Agent"]];

// Demo-only: hidden unless the backend reports demo access is on.
export const SwitchRoleMenu = ({ variant = "menu" }) => {
  const { user, enterDemo } = useAuth();
  const { data } = useDemoAccess();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  if (!data?.enabled || !user) return null;

  const switchTo = async (role) => {
    if (role === user.role) return;
    setBusy(true);
    setFailed(false);
    try {
      const next = await enterDemo(role);
      queryClient.removeQueries({ predicate: (q) => q.queryKey[0] !== "demo-access" });
      navigate(homePathFor(next.role), { replace: true });
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  if (variant === "row") {
    return (
      <div className="px-2 pb-1 pt-2" data-testid={SHELL.switchRoleRow}>
        <p className="px-3 pb-2 text-label text-white opacity-75">Switch role</p>
        <div className="grid grid-cols-3 gap-1.5">
          {ROLES.map(([role, label]) => (
            <button
              key={role}
              type="button"
              disabled={busy || role === user.role}
              onClick={() => switchTo(role)}
              data-testid={SHELL.switchRoleMobileOption(role)}
              className={`h-11 rounded-pill text-small font-medium ${role === user.role ? "bg-lime text-ink" : "border border-lime text-white hover:bg-lime-hover hover:text-ink"}`}
            >
              {label}
            </button>
          ))}
        </div>
        {failed && <p role="alert" className="px-3 pt-2 text-label text-white">Could not switch. Try again.</p>}
      </div>
    );
  }

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <PillButton variant="outline" className="hidden px-3.5 sm:inline-flex" disabled={busy} aria-label="Switch role" title="Switch role" data-testid={SHELL.switchRole}>
          {busy ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <Repeat size={16} aria-hidden="true" />}
        </PillButton>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56 rounded-card p-1.5" data-testid={SHELL.switchRoleMenu}>
        <DropdownMenuLabel className="text-label font-medium text-mute">View the demo as</DropdownMenuLabel>
        {failed && <p role="alert" data-testid={SHELL.switchRoleError} className="px-2 pb-1 text-label text-red-700">Could not switch. Try again.</p>}
        <DropdownMenuSeparator />
        {ROLES.map(([role, label]) => (
          <DropdownMenuItem
            key={role}
            onSelect={() => switchTo(role)}
            data-testid={SHELL.switchRoleOption(role)}
            className="flex cursor-pointer items-center justify-between rounded-control px-3 py-2.5 text-small text-ink"
          >
            {label}
            {role === user.role && <Check size={16} aria-label="Current role" />}
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  );
};
