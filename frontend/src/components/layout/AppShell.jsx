import { Outlet } from "react-router-dom";
import { SHELL } from "@/constants/testIds";
import { AppHeader } from "@/components/layout/AppHeader";

export const AppShell = () => (
  <div className="min-h-screen bg-white text-ink">
    <a
      href="#main"
      data-testid={SHELL.skipLink}
      className="sr-only rounded-pill bg-ink px-5 py-3 text-small text-white focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50"
    >
      Skip to content
    </a>
    <AppHeader />
    <main tabIndex={-1} id="main" data-testid={SHELL.main} className="mx-auto w-full max-w-container px-gutter pb-section pt-12">
      <Outlet />
    </main>
  </div>
);
