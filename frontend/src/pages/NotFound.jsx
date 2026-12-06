import { Link } from "react-router-dom";
import { PAGE } from "@/constants/testIds";
import { PillButton } from "@/components/common/PillButton";

export default function NotFound() {
  return (
    <section data-testid={PAGE.root("not-found")} className="max-w-2xl space-y-6">
      <h1 data-testid={PAGE.title("not-found")} className="text-h2 text-ink">Page not found</h1>
      <p className="text-body text-mute">This address does not exist in FieldCollect.</p>
      <PillButton as={Link} to="/" data-testid={PAGE.notFoundHome}>Go to start</PillButton>
    </section>
  );
}
