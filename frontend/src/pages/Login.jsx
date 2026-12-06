import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { PillButton } from "@/components/common/PillButton";
import { SessionLoading } from "@/components/layout/RoleGuard";
import { LOGIN, PREVIEW } from "@/constants/testIds";
import { useAuth } from "@/context/AuthContext";
import { useHealth } from "@/hooks/useHealth";
import { homePathFor } from "@/utils/navigation";

const FIELD = "h-control w-full rounded-control border bg-white px-4 text-body text-ink placeholder:text-mute";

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

const validate = ({ email, password }) => {
  const errors = {};
  if (!/^[^\s@]+@[^\s@]+$/.test(email.trim())) errors.email = "Enter your work email address.";
  if (!password) errors.password = "Enter your password.";
  return errors;
};

const messageFor = (error) => {
  if (!error.response) return "Cannot reach the server. Check your connection and try again.";
  return error.response.data?.error?.message || "Sign-in failed. Please try again.";
};

export default function Login() {
  const { user, loading, login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (loading) return <SessionLoading />;
  if (user) return <Navigate to={homePathFor(user.role)} replace />;

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    const found = validate(form);
    setErrors(found);
    setServerError("");
    if (Object.keys(found).length) return;
    setSubmitting(true);
    try {
      const signedIn = await login(form.email.trim(), form.password);
      navigate(homePathFor(signedIn.role), { replace: true });
    } catch (error) {
      setServerError(messageFor(error));
      setSubmitting(false);
    }
  };

  return (
    <section className="mx-auto flex max-w-3xl flex-col items-center space-y-8 py-6 text-center sm:py-12">
      <h1 data-testid={PREVIEW.title} className="text-display text-ink">
        Verify first. Then recover.
      </h1>
      <p className="max-w-xl text-body text-mute">
        FieldCollect checks every payment against the lender's own records before anyone is asked to contact a borrower.
      </p>
      <form data-testid={LOGIN.form} onSubmit={submit} noValidate className="w-full max-w-md space-y-5 rounded-card border bg-white p-6 text-left shadow-card sm:p-8">
        <h2 className="text-h3 text-ink">Sign in</h2>
        <div className="space-y-2">
          <label htmlFor="login-email" className="text-small font-medium text-ink">Email</label>
          <input id="login-email" data-testid={LOGIN.emailInput} type="email" autoComplete="username" value={form.email} onChange={update("email")} aria-invalid={!!errors.email} aria-describedby="login-email-error" className={FIELD} placeholder="name@company.com" />
          {errors.email && <p id="login-email-error" data-testid={LOGIN.emailError} className="text-small text-ink">{errors.email}</p>}
        </div>
        <div className="space-y-2">
          <label htmlFor="login-password" className="text-small font-medium text-ink">Password</label>
          <input id="login-password" data-testid={LOGIN.passwordInput} type="password" autoComplete="current-password" value={form.password} onChange={update("password")} aria-invalid={!!errors.password} aria-describedby="login-password-error" className={FIELD} />
          {errors.password && <p id="login-password-error" data-testid={LOGIN.passwordError} className="text-small text-ink">{errors.password}</p>}
        </div>
        {serverError && (
          <p data-testid={LOGIN.formError} role="alert" className="rounded-control border border-red-200 bg-red-50 px-4 py-3 text-small text-red-700">
            {serverError}
          </p>
        )}
        <PillButton type="submit" className="w-full" disabled={submitting} data-testid={LOGIN.submitButton}>
          {submitting ? <><Loader2 size={18} className="animate-spin" aria-hidden="true" /> Signing in…</> : "Sign in"}
        </PillButton>
        <p data-testid={LOGIN.demoAccounts} className="text-label text-mute">
          Demo accounts (synthetic data): manager@, agent@ and admin@demo.fieldcollect. Passwords are issued by the administrator.
        </p>
      </form>
      <HealthLine />
    </section>
  );
}
