import { useEffect, useState } from "react";
import { Menu, X } from "lucide-react";
import { BrandMark } from "@/components/layout/BrandMark";
import { APP_ENTRY_PATH, LOGIN_PATH, NAV_LINKS, PillLink } from "./shared";

const MobileMenu = ({ onClose }) => (
  <div id="landing-mobile-menu" data-testid="landing-mobile-menu" className="mt-2 rounded-panel bg-ink p-4 shadow-float lg:hidden">
    <ul className="space-y-1">
      {NAV_LINKS.map((l) => (
        <li key={l.id}>
          <a href={`#${l.id}`} onClick={onClose} data-testid={`landing-mobile-nav-${l.id}`} className="fc-focus block rounded-control px-4 py-3 text-body text-white fc-hover-white-10">
            {l.label}
          </a>
        </li>
      ))}
    </ul>
    <div className="mt-3 grid grid-cols-2 gap-2">
      <PillLink to={LOGIN_PATH} variant="ghostDark" data-testid="landing-mobile-sign-in">Sign In</PillLink>
      <PillLink to={APP_ENTRY_PATH} data-testid="landing-mobile-get-started">Get Started</PillLink>
    </div>
  </div>
);

export const LandingHeader = () => {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open]);
  return (
    <header className="fixed inset-x-0 top-4 z-40 px-4" data-testid="landing-header">
      <nav aria-label="Landing" className="mx-auto max-w-[1120px]">
        <div className="flex h-16 items-center justify-between gap-4 rounded-pill bg-ink pl-5 pr-2 shadow-float">
          <a href="#overview" className="fc-focus rounded-pill" data-testid="landing-brand-link" aria-label="FieldCollect, back to top">
            <BrandMark />
          </a>
          <ul className="hidden items-center gap-1 lg:flex">
            {NAV_LINKS.map((l) => (
              <li key={l.id}>
                <a href={`#${l.id}`} data-testid={`landing-nav-${l.id}`} className="fc-focus rounded-pill px-4 py-2 text-small fc-t-white-80 transition-colors">
                  {l.label}
                </a>
              </li>
            ))}
          </ul>
          <div className="hidden items-center gap-2 lg:flex">
            <PillLink to={LOGIN_PATH} variant="ghostDark" data-testid="landing-sign-in-btn">Sign In</PillLink>
            <PillLink to={APP_ENTRY_PATH} data-testid="landing-get-started-btn">Get Started</PillLink>
          </div>
          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
            aria-controls="landing-mobile-menu"
            aria-label={open ? "Close menu" : "Open menu"}
            data-testid="landing-menu-toggle"
            className="fc-focus inline-flex h-12 w-12 items-center justify-center rounded-pill fc-bg-white-10 text-white lg:hidden"
          >
            {open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
        {open && <MobileMenu onClose={() => setOpen(false)} />}
      </nav>
    </header>
  );
};
