import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { LogOut, Menu, X } from "lucide-react";
import { SHELL } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { useDemoAccess } from "@/hooks/useDemoAccess";
import { PillButton } from "@/components/common/PillButton";
import { BrandMark } from "@/components/layout/BrandMark";
import { DemoBanner } from "@/components/layout/DemoBanner";
import { MobileMenu, NavLinks } from "@/components/layout/NavLinks";
import { SwitchRoleMenu } from "@/components/layout/SwitchRoleMenu";
import { ROLE_LABELS, homePathFor, navFor } from "@/utils/navigation";

const MENU_ID = "mobile-navigation";

export const AppHeader = () => {
  const { user, logout } = useAuth();
  const { data: demo } = useDemoAccess();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const items = user ? navFor(user.role) : [];

  useEffect(() => setOpen(false), [location.pathname]);
  useEffect(() => {
    const onKey = (event) => event.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  const handleSignOut = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <header data-testid={SHELL.header} className="sticky top-0 z-40 bg-white">
      <div className="mx-auto max-w-container px-gutter pb-3 pt-3">
        <div className="relative">
          <div className="on-ink flex items-center justify-between gap-3 rounded-pill bg-ink py-2 pl-5 pr-2 shadow-nav">
            <Link to={user ? homePathFor(user.role) : "/login"} aria-label="FieldCollect home" data-testid={SHELL.brand} className="rounded-pill">
              <BrandMark />
            </Link>
            <NavLinks items={items} />
            {user && (
              <div className="flex items-center gap-2">
                <span data-testid={SHELL.roleChip} className={`hidden h-8 items-center whitespace-nowrap rounded-pill bg-surface-soft px-3 text-label font-medium text-ink ${demo?.enabled ? "" : "xl:inline-flex"}`}>
                  {ROLE_LABELS[user.role]}
                </span>
                <PillButton
                  variant="outline"
                  className="px-4 lg:hidden"
                  aria-label={open ? "Close menu" : "Open menu"}
                  aria-expanded={open}
                  aria-controls={MENU_ID}
                  data-testid={SHELL.menuButton}
                  onClick={() => setOpen((value) => !value)}
                >
                  {open ? <X size={18} aria-hidden="true" /> : <Menu size={18} aria-hidden="true" />}
                </PillButton>
                <SwitchRoleMenu />
                <PillButton variant="outline" className="px-3.5 sm:px-6 lg:px-3.5 xl:px-6" aria-label="Sign out" data-testid={SHELL.signOut} onClick={handleSignOut}>
                  <LogOut size={16} aria-hidden="true" className="hidden lg:block xl:hidden" />
                  <span className="lg:hidden xl:inline">Sign out</span>
                </PillButton>
              </div>
            )}
          </div>
          {user && open && <MobileMenu id={MENU_ID} items={items} roleLabel={ROLE_LABELS[user.role]}><SwitchRoleMenu variant="row" /></MobileMenu>}
        </div>
      </div>
      <DemoBanner />
    </header>
  );
};
