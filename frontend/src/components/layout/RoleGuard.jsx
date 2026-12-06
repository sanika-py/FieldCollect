import { Navigate, useLocation } from "react-router-dom";
import { LOGIN } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { homePathFor } from "@/utils/navigation";

export const SessionLoading = () => (
  <p data-testid={LOGIN.sessionLoading} role="status" className="py-12 text-body text-mute">
    Checking your session…
  </p>
);

export const RoleGuard = ({ roles, children }) => {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <SessionLoading />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (!roles.includes(user.role)) return <Navigate to={homePathFor(user.role)} replace />;
  return children;
};
