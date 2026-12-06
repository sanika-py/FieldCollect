import { NavLink } from "react-router-dom";
import { SHELL } from "@/constants/testIds";
import { cn } from "@/lib/utils";

const linkClass = ({ isActive }) =>
  cn(
    "inline-flex h-10 items-center whitespace-nowrap rounded-pill px-2 text-small xl:px-3.5 font-medium transition-[background-color,opacity] duration-150",
    isActive ? "bg-lime text-ink" : "text-white opacity-75 hover:opacity-100",
  );

export const NavLinks = ({ items }) => (
  <nav aria-label="Primary" data-testid={SHELL.nav} className="hidden items-center gap-0.5 lg:flex xl:gap-1">
    {items.map((item) => (
      <NavLink key={item.key} to={item.path} className={linkClass} data-testid={SHELL.navLink(item.key)}>
        {item.label}
      </NavLink>
    ))}
  </nav>
);

export const MobileMenu = ({ id, items, roleLabel, children }) => (
  <div
    id={id}
    data-testid={SHELL.mobileMenu}
    className="absolute inset-x-0 top-full z-50 mt-2 space-y-1 rounded-panel bg-ink p-3 shadow-float lg:hidden on-ink"
  >
    <nav aria-label="Primary mobile" className="flex flex-col gap-1">
      {items.map((item) => (
        <NavLink
          key={item.key}
          to={item.path}
          data-testid={SHELL.mobileNavLink(item.key)}
          className={({ isActive }) =>
            cn(
              "flex h-12 items-center rounded-pill px-5 text-small font-medium",
              isActive ? "bg-lime text-ink" : "text-white hover:bg-surface-soft hover:text-ink",
            )
          }
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
    <p className="px-5 pb-2 pt-1 text-label text-white opacity-75">Signed in as {roleLabel}</p>
    {children}
  </div>
);
