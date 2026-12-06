import { Navigate, useNavigate } from "react-router-dom";
import { PillButton } from "@/components/common/PillButton";
import { PREVIEW } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { useHealth } from "@/hooks/useHealth";
import { ROLES, ROLE_LABELS, homePathFor } from "@/utils/navigation";

const HealthLine = () => {
  const { data, isLoading, isError } = useHealth();
  let text = "Checking system status…";
  if (isError) text = "System status: API unreachable";
  else if (!isLoading) text = `System status: API ${data.status}, database ${data.db}, version ${data.version}`;
  return (
    <p data-testid={PREVIEW.healthStatus} role="status" className="text-small text-mute">
      {text}
    </p>
  );
};

export default function Login() {
  const { user, signInPreview } = useAuth();
  const navigate = useNavigate();
  if (user) return <Navigate to={homePathFor(user.role)} replace />;

  const preview = (role) => {
    signInPreview(role);
    navigate(homePathFor(role));
  };

  return (
    <section className="mx-auto flex max-w-3xl flex-col items-center space-y-8 py-6 text-center sm:py-12">
      <h1 data-testid={PREVIEW.title} className="text-display text-ink">
        Verify first. Then recover.
      </h1>
      <p className="max-w-xl text-body text-mute">
        FieldCollect checks every payment against the lender's own records before anyone is asked to contact a borrower.
      </p>
      <div className="w-full max-w-xl space-y-4 rounded-card border bg-white p-6 text-left sm:p-8">
        <h2 className="text-h3 text-ink">Shell preview</h2>
        <p className="text-small text-mute">
          Real sign-in is added in Step 4. These buttons only switch which navigation you see; no data is accessed.
        </p>
        <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
          <PillButton data-testid={PREVIEW.asRole(ROLES.MANAGER)} onClick={() => preview(ROLES.MANAGER)}>
            {ROLE_LABELS.MANAGER}
          </PillButton>
          <PillButton variant="secondary" data-testid={PREVIEW.asRole(ROLES.AGENT)} onClick={() => preview(ROLES.AGENT)}>
            {ROLE_LABELS.AGENT}
          </PillButton>
          <PillButton variant="secondary" data-testid={PREVIEW.asRole(ROLES.ADMIN)} onClick={() => preview(ROLES.ADMIN)}>
            {ROLE_LABELS.ADMIN}
          </PillButton>
        </div>
      </div>
      <HealthLine />
    </section>
  );
}
