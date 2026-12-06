import { StubPage } from "@/components/common/StubPage";
import { DemoRequestsPanel } from "@/components/admin/DemoRequestsPanel";

export default function Admin() {
  return (
    <div className="space-y-12">
      <StubPage pageKey="admin" title="Administration" description="Users and roles, import jobs and data-source sync status." plannedStep="a later step" />
      <DemoRequestsPanel />
    </div>
  );
}
