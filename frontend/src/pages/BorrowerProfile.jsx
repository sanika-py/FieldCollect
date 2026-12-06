import { Link, useParams } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { ActivityPanel, ReconciliationPanel, RecommendationPanel, VerificationPanel } from "@/components/borrowers/EvidencePanels";
import { LoansPanel } from "@/components/borrowers/LoansPanel";
import { PaymentsPanel } from "@/components/borrowers/PaymentsPanel";
import { ProfileHeader } from "@/components/borrowers/ProfileHeader";
import { SchedulePanel } from "@/components/borrowers/SchedulePanel";
import { SourcesPanel } from "@/components/borrowers/SourcesPanel";
import { PillButton } from "@/components/common/PillButton";
import { PROFILE } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { useBorrower } from "@/hooks/useBorrowers";

export default function BorrowerProfile() {
  const { borrowerId } = useParams();
  const { user } = useAuth();
  const { data, isLoading, isError, error, refetch } = useBorrower(borrowerId);

  if (isLoading) return <p data-testid={PROFILE.loading} role="status" className="flex items-center gap-3 py-12 text-body text-mute"><Loader2 size={18} className="animate-spin" aria-hidden="true" /> Loading borrower…</p>;
  if (isError && error.response?.status === 404) {
    return (
      <div data-testid={PROFILE.notFound} className="space-y-4 py-8">
        <h1 className="text-h2 text-ink">Borrower not found</h1>
        <p className="text-body text-mute">This borrower does not exist or is not assigned to you.</p>
        <PillButton as={Link} to="/borrowers">Back to borrowers</PillButton>
      </div>
    );
  }
  if (isError) {
    return (
      <div data-testid={PROFILE.error} role="alert" className="space-y-4 py-8">
        <p className="text-body text-ink">This borrower could not be loaded.</p>
        <PillButton onClick={() => refetch()}>Try again</PillButton>
      </div>
    );
  }
  return (
    <section data-testid={PROFILE.page} className="space-y-8">
      <ProfileHeader profile={data.profile} />
      <LoansPanel loans={data.loans} />
      <SchedulePanel loans={data.loans} />
      <PaymentsPanel payments={data.payments} />
      <VerificationPanel latest={data.latest_verification} overall={data.overall_verification} borrowerId={data.profile.id} canRun={user.role !== "ADMIN"} />
      <ReconciliationPanel records={data.reconciliation} />
      <ActivityPanel activities={data.activities} />
      <RecommendationPanel recommendation={data.recommendation} />
      <SourcesPanel sync={data.sync} />
    </section>
  );
}
