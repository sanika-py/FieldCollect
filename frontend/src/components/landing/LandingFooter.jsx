import { Link } from "react-router-dom";
import { BrandMark } from "@/components/layout/BrandMark";
import { LOGIN_PATH } from "./shared";

const ANCHORS = [
  ["overview", "Overview"],
  ["how-it-works", "How It Works"],
  ["features", "Features"],
  ["demo", "Request a Demo"],
];
const PAGES = [["/privacy", "Privacy Policy", "privacy"], ["/terms", "Terms of Use", "terms"], [LOGIN_PATH, "Sign In", "sign-in"]];
const LINK_CLS = "fc-focus rounded-pill text-small fc-t-white-70 transition-colors";

export const LandingFooter = ({ base = "" }) => (
  <footer data-testid="landing-footer" className="bg-ink text-white">
    <div className="mx-auto flex max-w-container flex-col gap-10 px-gutter py-14 md:flex-row md:items-start md:justify-between">
      <div className="max-w-sm space-y-3">
        <BrandMark />
        <p className="text-small fc-t-white-70">Verification-first debt recovery decision support.</p>
      </div>
      <nav aria-label="Footer" className="space-y-4">
        <ul className="flex flex-wrap gap-x-8 gap-y-3">
          {ANCHORS.map(([id, label]) => (
            <li key={id}><a href={`${base}#${id}`} className={LINK_CLS} data-testid={`landing-footer-${id}`}>{label}</a></li>
          ))}
        </ul>
        <ul className="flex flex-wrap gap-x-8 gap-y-3">
          {PAGES.map(([to, label, key]) => (
            <li key={key}><Link to={to} className={LINK_CLS} data-testid={`landing-footer-${key}`}>{label}</Link></li>
          ))}
        </ul>
      </nav>
    </div>
    <div className="mx-auto max-w-container border-t fc-b-white-10 px-gutter py-6">
      <p data-testid="landing-footer-copyright" className="text-label fc-t-white-60">© {new Date().getFullYear()} FieldCollect. All sample data is synthetic.</p>
    </div>
  </footer>
);
