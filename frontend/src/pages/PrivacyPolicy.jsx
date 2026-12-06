import { LegalLayout } from "@/components/landing/LegalLayout";

const SECTIONS = [
  { heading: "What we collect", items: [
    "From people who sign in: name, work email, role and organisation. Passwords are stored only as a one-way hash, never in plain text.",
    "A session cookie (fc_session) that keeps you signed in for up to 8 hours. It cannot be read by page scripts and is cleared when you sign out.",
    "From the demo request form: your name, work email, organisation, role, optional message and the network address the request came from.",
    "A record of important actions inside the app, such as verification runs, reconciliation, recommendation decisions and recorded case activity.",
  ] },
  { heading: "Borrower data in this MVP", items: [
    "All borrower, loan and payment records in this MVP are synthetic sample data. Please do not upload real borrower information.",
    "FieldCollect is not connected to any live bank, UPI, NACH or lender system.",
  ] },
  { heading: "How we use it", items: [
    "To sign you in and show only what your role and organisation allow.",
    "To keep a traceable audit trail of important actions.",
    "To reply to demo requests. Each request is saved in the app and sent to the FieldCollect team as an email alert.",
    "To limit spam on the demo request form, using the network address of each request.",
  ] },
  { heading: "Who we share it with", items: [
    "We do not sell your information or use it for advertising.",
    "Demo request alerts are delivered through an email delivery service that sends the message on our behalf.",
    "Records of one organisation are kept separate from every other organisation using the app.",
  ] },
  { heading: "How long we keep it", items: [
    "Account and audit records are kept while this MVP is running.",
    "Demo requests are kept until the team no longer needs them to arrange a walkthrough.",
  ] },
  { heading: "Your choices", items: [
    "You can ask for your demo request details to be corrected or removed by sending a new request through the demo form that says so.",
    "Signing out clears your session cookie on that device.",
  ] },
];

export default function PrivacyPolicy() {
  return <LegalLayout testId="privacy-page" title="Privacy Policy" intro="This page explains what information FieldCollect handles, why, and what we do not do with it." sections={SECTIONS} />;
}
