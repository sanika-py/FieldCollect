import { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Loader2 } from "lucide-react";
import { api } from "@/services/api";
import { Section, SectionHeading } from "./shared";

const ROLES = [
  ["LENDING_OPERATIONS", "Lending operations"],
  ["COLLECTIONS_MANAGER", "Collections manager"],
  ["FIELD_RECOVERY", "Field recovery"],
  ["OTHER", "Other"],
];
const EMPTY = { name: "", email: "", organization: "", role: "", message: "", consent: false, website: "" };
const FIELD = "fc-focus-dark h-12 w-full rounded-control border border-border bg-white px-4 text-body text-ink transition-colors focus:border-ink";

const validate = (f) => {
  const e = {};
  if (f.name.trim().length < 2) e.name = "Enter your name.";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(f.email.trim())) e.email = "Enter a valid work email.";
  if (f.organization.trim().length < 2) e.organization = "Enter your organisation.";
  if (!f.role) e.role = "Choose your role.";
  if (!f.consent) e.consent = "Please accept the privacy policy.";
  return e;
};

const Field = ({ id, label, error, optional, children }) => (
  <div className="space-y-2">
    <label htmlFor={id} className="text-small font-medium text-ink">{label}{optional && <span className="font-normal text-mute"> (optional)</span>}</label>
    {children}
    {error && <p id={`${id}-error`} data-testid={`${id}-error`} className="text-label text-red-700">{error}</p>}
  </div>
);

const Success = ({ onReset }) => (
  <div data-testid="demo-request-success" role="status" className="flex h-full flex-col justify-center rounded-panel bg-lime-soft p-8 sm:p-10">
    <CheckCircle2 size={28} className="text-ink" aria-hidden="true" />
    <p className="mt-6 text-h3 font-medium text-ink">Thanks, your request is in.</p>
    <p className="mt-2 text-body text-mute">The FieldCollect team will reply to your work email to arrange a walkthrough.</p>
    <button type="button" onClick={onReset} data-testid="demo-request-another-btn" className="fc-focus-dark mt-8 self-start text-small font-medium text-ink underline underline-offset-4">Send another request</button>
  </div>
);

export const DemoRequestSection = () => {
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [status, setStatus] = useState("idle");
  const [serverError, setServerError] = useState("");
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value }));
  const aria = (k) => ({ "aria-invalid": !!errors[k], "aria-describedby": errors[k] ? `demo-${k}-error` : undefined });

  const submit = async (e) => {
    e.preventDefault();
    const found = validate(form);
    setErrors(found);
    if (Object.keys(found).length) return;
    setStatus("sending");
    setServerError("");
    try {
      await api.post("/v1/demo-requests", { ...form, message: form.message.trim() || null });
      setStatus("sent");
      setForm(EMPTY);
    } catch (err) {
      setStatus("idle");
      setServerError(err.response?.data?.error?.message || "We could not send your request. Please try again.");
    }
  };

  return (
    <Section id="demo" testId="landing-demo-section">
      <div className="grid gap-12 lg:grid-cols-[1fr_1.2fr] lg:gap-16">
        <SectionHeading eyebrow="Request a demo" title="See FieldCollect With Your Team." intro="Tell us a little about your lending or collections team and we will arrange a guided walkthrough using the sample data." testId="landing-demo-title" />
        {status === "sent" ? <Success onReset={() => setStatus("idle")} /> : (
          <form noValidate onSubmit={submit} data-testid="demo-request-form" className="space-y-5 rounded-panel border border-border bg-surface p-6 sm:p-8">
            <div className="grid gap-5 sm:grid-cols-2">
              <Field id="demo-name" label="Full name" error={errors.name}><input id="demo-name" data-testid="demo-name-input" autoComplete="name" value={form.name} onChange={set("name")} maxLength={80} className={FIELD} {...aria("name")} /></Field>
              <Field id="demo-email" label="Work email" error={errors.email}><input id="demo-email" data-testid="demo-email-input" type="email" autoComplete="email" value={form.email} onChange={set("email")} className={FIELD} {...aria("email")} /></Field>
              <Field id="demo-organization" label="Organisation" error={errors.organization}><input id="demo-organization" data-testid="demo-organization-input" autoComplete="organization" value={form.organization} onChange={set("organization")} maxLength={120} className={FIELD} {...aria("organization")} /></Field>
              <Field id="demo-role" label="Your role" error={errors.role}>
                <select id="demo-role" data-testid="demo-role-select" value={form.role} onChange={set("role")} className={FIELD} {...aria("role")}>
                  <option value="" disabled>Choose one</option>
                  {ROLES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                </select>
              </Field>
            </div>
            <Field id="demo-message" label="What would you like to see?" optional>
              <textarea id="demo-message" data-testid="demo-message-input" rows={4} maxLength={1000} value={form.message} onChange={set("message")} className={`${FIELD} h-auto py-3`} />
            </Field>
            <input type="text" name="website" tabIndex={-1} autoComplete="off" aria-hidden="true" value={form.website} onChange={set("website")} className="hidden" />
            <div>
              <label className="flex items-start gap-3 text-small text-ink">
                <input type="checkbox" data-testid="demo-consent-checkbox" checked={form.consent} onChange={set("consent")} className="mt-0.5 h-5 w-5 accent-[var(--color-ink)]" {...aria("consent")} />
                <span>I agree that FieldCollect may use these details to reply to my request, as described in the <Link to="/privacy" target="_blank" rel="noopener" data-testid="demo-privacy-link" className="fc-focus-dark font-medium underline underline-offset-4">Privacy Policy</Link> (opens in a new tab).</span>
              </label>
              {errors.consent && <p id="demo-consent-error" data-testid="demo-consent-error" className="mt-2 text-label text-red-700">{errors.consent}</p>}
            </div>
            {serverError && <p role="alert" data-testid="demo-request-error" className="rounded-control border border-red-200 bg-red-50 px-4 py-3 text-small text-red-700">{serverError}</p>}
            <button type="submit" disabled={status === "sending"} data-testid="demo-request-submit-btn" className="fc-focus-dark inline-flex h-12 items-center justify-center gap-2 rounded-pill bg-ink px-7 text-small font-medium text-white transition-colors fc-hover-ink disabled:opacity-60">
              {status === "sending" && <Loader2 size={16} className="animate-spin" aria-hidden="true" />}
              {status === "sending" ? "Sending" : "Request a walkthrough"}
            </button>
          </form>
        )}
      </div>
    </Section>
  );
};
