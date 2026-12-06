import { useQuery } from "@tanstack/react-query";
import { Navigate } from "react-router-dom";
import { PasswordSignInForm } from "@/components/auth/PasswordSignInForm";
import { RoleSelect } from "@/components/auth/RoleSelect";
import { SessionLoading } from "@/components/layout/RoleGuard";
import { useAuth } from "@/context/AuthContext";
import { api } from "@/services/api";
import { homePathFor } from "@/utils/navigation";

// Demo role selection is shown only while the backend reports DEMO_ACCESS on; otherwise the original form returns.
export default function Login() {
  const { user, loading } = useAuth();
  const demo = useQuery({ queryKey: ["demo-access"], queryFn: async () => (await api.get("/v1/auth/demo-access")).data, staleTime: Infinity });

  if (loading || demo.isLoading) return <SessionLoading />;
  if (user) return <Navigate to={homePathFor(user.role)} replace />;
  return demo.data?.enabled ? <RoleSelect /> : <PasswordSignInForm />;
}
