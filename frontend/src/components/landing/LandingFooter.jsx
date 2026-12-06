import { Link } from "react-router-dom";
import { BrandMark } from "@/components/layout/BrandMark";
import { LOGIN_PATH } from "./shared";

const LINKS = [
  { href: "#overview", label: "Overview" },
  { href: "#how-it-works", label: "How It Works" },
  { href: "#features", label: "Features" },
];
const LINK_CLS = "fc-focus rounded-pill text-small fc-t-white-70 transition-colors";

export const LandingFooter = () => (
  <footer data-testid="landing-footer" className="bg-ink text-white">
    <div className="mx-auto flex max-w-container flex-col gap-10 px-gutter py-14 md:flex-row md:items-start md:justify-between">
      <div className="max-w-sm space-y-3">
        <BrandMark />
        <p className="text-small fc-t-white-70">Verification-first debt recovery decision support.</p>
      </div>
      <nav aria-label="Footer">
        <ul className="flex flex-wrap gap-x-8 gap-y-3">
          {LINKS.map((l) => (
            <li key={l.href}><a href={l.href} className={LINK_CLS} data-testid={`landing-footer-${l.href.slice(1)}`}>{l.label}</a></li>
          ))}
          <li><Link to={LOGIN_PATH} className={LINK_CLS} data-testid="landing-footer-sign-in">Sign In</Link></li>
        </ul>
      </nav>
    </div>
    <div className="mx-auto max-w-container border-t fc-b-white-10 px-gutter py-6">
      <p data-testid="landing-footer-copyright" className="text-label fc-t-white-60">© {new Date().getFullYear()} FieldCollect. All sample data is synthetic.</p>
    </div>
  </footer>
);
