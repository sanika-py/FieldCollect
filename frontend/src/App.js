import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { AppShell } from "@/components/layout/AppShell";
import { RoleGuard, SessionLoading } from "@/components/layout/RoleGuard";
import { NAV_ITEMS, homePathFor } from "@/utils/navigation";
import Admin from "@/pages/Admin";
import Audit from "@/pages/Audit";
import BorrowerProfile from "@/pages/BorrowerProfile";
import Borrowers from "@/pages/Borrowers";
import Cases from "@/pages/Cases";
import Dashboard from "@/pages/Dashboard";
import ExceptionDetail from "@/pages/ExceptionDetail";
import CaseDetail from "@/pages/CaseDetail";
import DesignCheck from "@/pages/DesignCheck";
import LandingPage from "@/pages/LandingPage";
import Login from "@/pages/Login";
import NotFound from "@/pages/NotFound";
import PrivacyPolicy from "@/pages/PrivacyPolicy";
import Terms from "@/pages/Terms";
import Reconciliation from "@/pages/Reconciliation";
import Recommendations from "@/pages/Recommendations";
import Verification from "@/pages/Verification";

const PAGES = {
  dashboard: Dashboard,
  borrowers: Borrowers,
  verification: Verification,
  reconciliation: Reconciliation,
  recommendations: Recommendations,
  cases: Cases,
  audit: Audit,
  admin: Admin,
};

const Home = () => {
  const { user, loading } = useAuth();
  if (loading) return <SessionLoading />;
  return user ? <Navigate to={homePathFor(user.role)} replace /> : <LandingPage />;
};

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/welcome" element={<LandingPage />} />
          <Route path="/privacy" element={<PrivacyPolicy />} />
          <Route path="/terms" element={<Terms />} />
          <Route element={<AppShell />}>
            <Route path="/login" element={<Login />} />
            <Route path="/design-check" element={<DesignCheck />} />
            {NAV_ITEMS.map(({ key, path, roles }) => {
              const Page = PAGES[key];
              return (
                <Route
                  key={key}
                  path={path}
                  element={
                    <RoleGuard roles={roles}>
                      <Page />
                    </RoleGuard>
                  }
                />
              );
            })}
            <Route path="/borrowers/:borrowerId" element={<RoleGuard roles={["MANAGER", "AGENT", "ADMIN"]}><BorrowerProfile /></RoleGuard>} />
            <Route path="/reconciliation/:exceptionId" element={<RoleGuard roles={["MANAGER", "ADMIN"]}><ExceptionDetail /></RoleGuard>} />
            <Route path="/cases/:caseId" element={<RoleGuard roles={["MANAGER", "AGENT"]}><CaseDetail /></RoleGuard>} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
